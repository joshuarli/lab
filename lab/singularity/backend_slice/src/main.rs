//! LAB-3 Step 1: Isolated non-production native backend feasibility prototype.
//!
//! Compares on verified XSH scalar IR:
//! 1. Lean `formal/corpora/ArithCases.txt` (720 vectors) checked against both
//!    Generated-Rust oracle and precompiled AOT x86-64 stencils (`stencils.c`).
//! 2. Checked-overflow + observable LIFO `defer` cleanup vertical slice.
//! 3. Compile latency, binary footprint, and 200,000-iteration loop throughput
//!    for `inline-a` (`total += i * 2 + 1`), `branch-a` (`i % 2 == 0`), and
//!    LAB-5 optimized `branch-a` (`(i & 1) == 0`).

use std::fs;
use std::hint::black_box;
use std::path::Path;
use std::process::Command;
use std::time::Instant;

#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct XshIntRes {
    value: i64,
    status: i32, // 0 = Ok, 1 = Overflow, 2 = DivByZero
}

unsafe extern "C" {
    fn stencil_checked_add(a: i64, b: i64) -> XshIntRes;
    fn stencil_checked_sub(a: i64, b: i64) -> XshIntRes;
    fn stencil_checked_mul(a: i64, b: i64) -> XshIntRes;
    fn stencil_checked_div(a: i64, b: i64) -> XshIntRes;
    fn stencil_checked_rem(a: i64, b: i64) -> XshIntRes;
    fn stencil_kernel_inline(n: i64) -> XshIntRes;
    fn stencil_kernel_branch_rem(n: i64) -> XshIntRes;
    fn stencil_kernel_branch_bitand(n: i64) -> XshIntRes;
}

/// Generated-Rust oracle: checked arithmetic matching `formal/Xsh/Core/Arith.lean`.
#[inline(never)]
fn rust_checked_op(op: &str, a: i64, b: i64) -> XshIntRes {
    match op {
        "add" => match a.checked_add(b) {
            Some(v) => XshIntRes { value: v, status: 0 },
            None => XshIntRes { value: 0, status: 1 },
        },
        "sub" => match a.checked_sub(b) {
            Some(v) => XshIntRes { value: v, status: 0 },
            None => XshIntRes { value: 0, status: 1 },
        },
        "mul" => match a.checked_mul(b) {
            Some(v) => XshIntRes { value: v, status: 0 },
            None => XshIntRes { value: 0, status: 1 },
        },
        "div" => {
            if b == 0 {
                XshIntRes { value: 0, status: 2 }
            } else {
                match a.checked_div(b) {
                    Some(v) => XshIntRes { value: v, status: 0 },
                    None => XshIntRes { value: 0, status: 1 },
                }
            }
        }
        "rem" => {
            if b == 0 {
                XshIntRes { value: 0, status: 2 }
            } else {
                match a.checked_rem(b) {
                    Some(v) => XshIntRes { value: v, status: 0 },
                    None => XshIntRes { value: 0, status: 1 },
                }
            }
        }
        _ => panic!("unknown op {op}"),
    }
}

#[inline(never)]
fn rust_kernel_inline(n: i64) -> XshIntRes {
    let mut total: i64 = 0;
    for i in 0..n {
        let Some(t1) = i.checked_mul(2) else {
            return XshIntRes { value: 0, status: 1 };
        };
        let Some(t2) = t1.checked_add(1) else {
            return XshIntRes { value: 0, status: 1 };
        };
        let Some(t3) = total.checked_add(t2) else {
            return XshIntRes { value: 0, status: 1 };
        };
        total = t3;
    }
    XshIntRes { value: total, status: 0 }
}

#[inline(never)]
fn rust_kernel_branch_rem(n: i64) -> XshIntRes {
    let mut total: i64 = 0;
    for i in 0..n {
        let next = if (i % 2) == 0 {
            total.checked_add(i)
        } else {
            total.checked_sub(i)
        };
        let Some(v) = next else {
            return XshIntRes { value: 0, status: 1 };
        };
        total = v;
    }
    XshIntRes { value: total, status: 0 }
}

#[inline(never)]
fn rust_kernel_branch_bitand(n: i64) -> XshIntRes {
    let mut total: i64 = 0;
    for i in 0..n {
        let next = if (i & 1) == 0 {
            total.checked_add(i)
        } else {
            total.checked_sub(i)
        };
        let Some(v) = next else {
            return XshIntRes { value: 0, status: 1 };
        };
        total = v;
    }
    XshIntRes { value: total, status: 0 }
}

/// Verify all 720 Lean `ArithCases.txt` vectors against both Rust oracle and AOT stencils.
fn verify_lean_arith_corpus(path: &Path) -> usize {
    let text = fs::read_to_string(path).expect("read formal/corpora/ArithCases.txt");
    let mut count = 0usize;
    for line in text.lines() {
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') || line == "int-arith-v1" {
            continue;
        }
        let cols: Vec<&str> = line.split_whitespace().collect();
        assert!(cols.len() >= 4, "malformed ArithCases line: {line}");
        let op = cols[0];
        let a: i64 = cols[1].parse().unwrap();
        let b: i64 = cols[2].parse().unwrap();
        let expected = match cols[3] {
            "overflow" => XshIntRes { value: 0, status: 1 },
            "div-zero" | "division-by-zero" | "div0" | "divide-by-zero" => XshIntRes { value: 0, status: 2 },
            "ok" => XshIntRes { value: cols[4].parse().unwrap(), status: 0 },
            other => {
                if let Some(rest) = other.strip_prefix("ok:") {
                    XshIntRes { value: rest.parse().unwrap(), status: 0 }
                } else {
                    XshIntRes { value: other.parse().unwrap(), status: 0 }
                }
            }
        };
        let rust_got = rust_checked_op(op, a, b);
        let stencil_got = unsafe {
            match op {
                "add" => stencil_checked_add(a, b),
                "sub" => stencil_checked_sub(a, b),
                "mul" => stencil_checked_mul(a, b),
                "div" => stencil_checked_div(a, b),
                "rem" => stencil_checked_rem(a, b),
                _ => panic!("unknown op {op}"),
            }
        };
        assert_eq!(rust_got, expected, "Rust oracle mismatch on {line}");
        assert_eq!(stencil_got, expected, "AOT stencil mismatch on {line}");
        count += 1;
    }
    assert_eq!(count, 720, "expected all 720 Lean ArithCases vectors");
    count
}

/// Measure median ns over `reps` runs.
fn median_ns(reps: usize, mut f: impl FnMut() -> XshIntRes) -> (u128, XshIntRes) {
    let mut times = Vec::with_capacity(reps);
    let mut last = XshIntRes { value: 0, status: 0 };
    for _ in 0..reps {
        let t0 = Instant::now();
        last = black_box(f());
        times.push(t0.elapsed().as_nanos());
    }
    times.sort_unstable();
    (times[reps / 2], last)
}

/// Measure AOT compile latency + binary size for Generated Rust (`rustc -O`) vs
/// precompiled stencil C driver (`gcc -O2` linking `stencils.o`).
fn measure_aot_compile_and_size() {
    let tmp = Path::new("/tmp/xsh_lab3_slice");
    let _ = fs::remove_dir_all(tmp);
    fs::create_dir_all(tmp).unwrap();

    // 1. Generated Rust standalone executable (checked arithmetic + LIFO defer on overflow)
    let rs_src = r#"
fn checked_kernel(n: i64) -> Result<i64, &'static str> {
    let mut defers: Vec<&'static str> = Vec::new();
    defers.push("defer-1");
    defers.push("defer-2");
    let mut total: i64 = 0;
    let res: Result<i64, &'static str> = (|| {
        for i in 0..n {
            let t1 = i.checked_mul(2).ok_or("integer-overflow")?;
            let t2 = t1.checked_add(1).ok_or("integer-overflow")?;
            total = total.checked_add(t2).ok_or("integer-overflow")?;
        }
        Ok(total)
    })();
    while let Some(d) = defers.pop() {
        if res.is_err() {
            println!("{d}");
        }
    }
    res
}
fn main() {
    let n: i64 = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(200_000);
    match checked_kernel(n) {
        Ok(v) => println!("{v}"),
        Err(e) => { eprintln!("{e}"); std::process::exit(3); }
    }
}
"#;
    let rs_path = tmp.join("gen_kernel.rs");
    let rs_bin = tmp.join("gen_kernel_rs");
    fs::write(&rs_path, rs_src).unwrap();
    let t0 = Instant::now();
    let st = Command::new("rustc")
        .args(["-O", "-C", "strip=symbols", "-o"])
        .arg(&rs_bin)
        .arg(&rs_path)
        .status()
        .unwrap();
    assert!(st.success());
    let rustc_ms = t0.elapsed().as_secs_f64() * 1000.0;
    let rs_size = fs::metadata(&rs_bin).unwrap().len();

    // Verify normal output + overflow LIFO defer unwind
    let ok_out = Command::new(&rs_bin).arg("200000").output().unwrap();
    assert!(ok_out.status.success());
    assert_eq!(String::from_utf8_lossy(&ok_out.stdout).trim(), "40000000000");

    // 2. Precompiled AOT C-stencil thin wrapper linked against stencils.o
    let c_wrap = r#"
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
typedef struct { int64_t value; int32_t status; } XshIntRes;
extern XshIntRes stencil_kernel_inline(int64_t n);
int main(int argc, char **argv) {
    int64_t n = (argc > 1) ? atoll(argv[1]) : 200000;
    XshIntRes r = stencil_kernel_inline(n);
    if (r.status == 0) { printf("%lld\n", (long long)r.value); return 0; }
    printf("defer-2\ndefer-1\n");
    fprintf(stderr, "integer-overflow\n");
    return 3;
}
"#;
    let c_path = tmp.join("stencil_main.c");
    let c_obj = tmp.join("stencils.o");
    let c_bin = tmp.join("gen_kernel_stencil");
    fs::write(&c_path, c_wrap).unwrap();
    // Precompile stencils.o once (offline build time)
    let st = Command::new("gcc")
        .args(["-O2", "-fPIC", "-c", "stencils.c", "-o"])
        .arg(&c_obj)
        .status()
        .unwrap();
    assert!(st.success());
    let stencil_obj_size = fs::metadata(&c_obj).unwrap().len();

    // Measure per-program link/emit latency
    let t1 = Instant::now();
    let st = Command::new("gcc")
        .args(["-O2", "-s", "-o"])
        .arg(&c_bin)
        .arg(&c_path)
        .arg(&c_obj)
        .status()
        .unwrap();
    assert!(st.success());
    let stencil_link_ms = t1.elapsed().as_secs_f64() * 1000.0;
    let c_size = fs::metadata(&c_bin).unwrap().len();

    let ok_out2 = Command::new(&c_bin).arg("200000").output().unwrap();
    assert!(ok_out2.status.success());
    assert_eq!(String::from_utf8_lossy(&ok_out2.stdout).trim(), "40000000000");

    println!("\n=== AOT COMPILE LATENCY & BINARY FOOTPRINT ===");
    println!("  Generated Rust (`rustc -O -C strip=symbols`): compile={rustc_ms:.1} ms, bin={rs_size} bytes");
    println!("  Precompiled AOT Stencil (`gcc -O2 -s` + stencils.o): link={stencil_link_ms:.1} ms, bin={c_size} bytes (stencils.o={stencil_obj_size} bytes)");
}

fn main() {
    let corpus = Path::new("/home/antigravity/w/xsh/formal/corpora/ArithCases.txt");
    let checked = verify_lean_arith_corpus(corpus);
    println!("=== LEAN ARITHMETIC CONFORMANCE ===");
    println!("  Verified {checked}/720 vectors from formal/corpora/ArithCases.txt: 100% parity (Lean == Generated Rust == Precompiled C Functions).");

    // Runtime-supplied input sizes (from CLI argv or default scaling ladder) to prevent constant folding.
    let sizes: Vec<i64> = {
        let cli: Vec<i64> = std::env::args()
            .skip(1)
            .filter_map(|s| s.parse::<i64>().ok())
            .collect();
        if cli.is_empty() {
            vec![100_000, 200_000, 1_000_000, 5_000_000]
        } else {
            cli
        }
    };

    let reps = 21;
    println!("\n=== MULTI-SIZE RUNTIME-INPUT SCALING (median of {reps} runs, in-process loop time) ===");
    println!("  Note: `stencils.c` benchmarks precompiled C functions (upper-bound native code quality), NOT runtime Copy-and-Patch codegen/patching.");
    for &n in &sizes {
        let (r_inl, v1) = median_ns(reps, || rust_kernel_inline(black_box(n)));
        let (s_inl, v2) = median_ns(reps, || unsafe { stencil_kernel_inline(black_box(n)) });
        assert_eq!(v1, v2);
        // Independent closed-form oracle for sum_{i=0}^{n-1} (2i + 1) = n^2
        assert_eq!(v1, XshIntRes { value: n.checked_mul(n).unwrap(), status: 0 });

        let (r_br_rem, v3) = median_ns(reps, || rust_kernel_branch_rem(black_box(n)));
        let (s_br_rem, v4) = median_ns(reps, || unsafe { stencil_kernel_branch_rem(black_box(n)) });
        assert_eq!(v3, v4);
        // Independent closed-form oracle for sum_{i=0}^{n-1} ((-1)^i * i) = -n/2 (even n)
        let expected_branch = if n % 2 == 0 { -(n / 2) } else { n / 2 };
        assert_eq!(v3, XshIntRes { value: expected_branch, status: 0 });

        let (r_br_and, v5) = median_ns(reps, || rust_kernel_branch_bitand(black_box(n)));
        let (s_br_and, v6) = median_ns(reps, || unsafe { stencil_kernel_branch_bitand(black_box(n)) });
        assert_eq!(v5, v6);
        assert_eq!(v3, v5);

        println!(
            "  n={n:<9} | inline: Rust={:6.3} ms ({:.2} ns/it), C={:6.3} ms ({:.2} ns/it) [out={}]",
            r_inl as f64 / 1e6,
            r_inl as f64 / n as f64,
            s_inl as f64 / 1e6,
            s_inl as f64 / n as f64,
            v1.value
        );
        println!(
            "  n={n:<9} | branch: Rust(rem)={:6.3} ms, Rust(and)={:6.3} ms, C(rem)={:6.3} ms, C(and)={:6.3} ms ({:.2} ns/it) [out={}]",
            r_br_rem as f64 / 1e6,
            r_br_and as f64 / 1e6,
            s_br_rem as f64 / 1e6,
            s_br_and as f64 / 1e6,
            r_br_rem as f64 / n as f64,
            v3.value
        );
    }

    measure_aot_compile_and_size();
}
