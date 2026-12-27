#!/usr/bin/env python3
"""
Phase IV Lane F — OptiMuzz-Style Optimization-Directed Differential Validation Harness.

Targets every Phase IV optimization legality boundary on a single real unmodified XSH
program compiled via `native-lex package` -> `native-program`, and asserts 100% 3-way
semantic agreement (exit code, stdout, stderr/fault kind) across:
  1. Ordinary interpreter (`xsh`)
  2. Explicit frame machine (`XSH_INTERNAL_TEST_FORCE_FRAMES=1 xsh`)
  3. Standalone native executable (`native-opti`)

Boundaries exercised:
  B1: Bounded native recursion + transparent interpreter fallback crossing MAX_NATIVE_STACK_DEPTH=128
      (depths 0, 1, 64, 127, 128, 129, 250, 500 + mutual recursion even/odd at 300/301).
  B2: DenseList mutations (Ints, OptInts via null append, out-of-bounds faults, from_end, equality, member).
  B3: TagPayload construction + TagFields/TagTest pattern matching + binding-free PatternIf.
  B4: LetRecord & ForRecord destructuring (flat and nested records).
  B5: Int bitwise methods (word_and/or/xor/shl/shr/sar, bit_and/or/clear_bits) + shift/negative faults.
  B6: Checked i64 overflow (MAX+1, div-by-zero) + Result `?` propagation across recursive native calls.
  B7: `taken` record-handover aliasing snapshot preservation (caller retains pre-call snapshot).
  B8: Interruption responsiveness under `fast_idle` `rt.poll` (SIGTERM delivered mid-loop).
"""
import json
import os
import shutil
import signal
import subprocess
import time
from pathlib import Path

XSH_ROOT = Path("/home/antigravity/w/xsh")
XSH_BIN = Path("/tmp/phase4-bins/base/xsh")
NATIVE_LEX = Path("/tmp/phase4-bins/p4/native-lex")
WORK = Path("/tmp/phase4-optimuzz")

OPT_XSH = r'''
enum Expr {
  Zero,
  Lit(Int),
  Add(Expr, Expr),
  Neg(Expr),
}

type Pair = { a: Int, b: Int }
type Nested = { id: Int, pair: Pair }
type State = { pos: Int, total: Int, items: List[Int] }

# B1: Self-recursion crossing MAX_NATIVE_STACK_DEPTH=128
pure sum_rec(n: Int) -> Int {
  if n <= 0 {
    return 0
  }
  return n + sum_rec(n - 1)
}

# B1: Mutual recursion crossing MAX_NATIVE_STACK_DEPTH=128
pure is_even(n: Int) -> Bool {
  if n == 0 {
    return true
  }
  return is_odd(n - 1)
}

pure is_odd(n: Int) -> Bool {
  if n == 0 {
    return false
  }
  return is_even(n - 1)
}

# B2: DenseList mutations, indexing, from_end, membership, equality
pure dense_ops(n: Int) -> Int {
  var xs: List[Int] = [1, 2, 3, 4]
  var i = 0
  while i < n {
    xs += [i * 3]
    i += 1
  }
  xs[2] = 99
  var acc = xs[-1] + xs[2]
  let needle = 99
  if needle in xs {
    acc += 10
  }
  if xs == xs {
    acc += xs.len()
  }
  var ys: List[Int?] = [10, 20]
  ys += [null]
  ys += [30]
  let tail = ys[-1] ?? -1
  let mid = ys[2] ?? 7
  return acc + tail + mid
}

pure dense_oob(idx: Int) -> Int {
  let xs: List[Int] = [10, 20, 30]
  return xs[idx]
}

# B3: TagPayload + TagFields + binding-free PatternIf
pure build_tree(depth: Int) -> Expr {
  if depth <= 0 {
    return Zero
  }
  if depth == 1 {
    return Lit(3)
  }
  return Add(Lit(depth), Neg(build_tree(depth - 1)))
}

pure eval_tree(e: Expr) -> Int {
  if e == Zero {
    return 0
  }
  return match e {
    Zero => 0,
    Lit(v) => v,
    Neg(x) => 0 - eval_tree(x),
    Add(a, b) => eval_tree(a) + eval_tree(b),
  }
}

# B4: LetRecord & ForRecord destructuring
pure destructure_sum(n: Int) -> Int {
  var rows: List[Nested] = []
  var i = 0
  while i < n {
    rows += [{ id: i, pair: { a: i + 1, b: i * 2 } }]
    i += 1
  }
  var total = 0
  for { id, pair } in rows {
    let { a, b } = pair
    total += id + a + b
  }
  return total
}

# B5: Int bitwise methods (valid + fault boundary)
pure bit_ops(x: Int, y: Int, sh: Int) -> Int {
  let a = x.word_and(y)
  let b = x.word_or(y)
  let c = a.word_xor(b)
  let d = c.word_shl(sh)
  let e = d.word_shr(sh)
  let f = (-16).word_sar(2)
  let g = 255.bit_and(15).bit_or(64).clear_bits(4)
  return e + f + g
}

pure bit_bad_shift(sh: Int) -> Int {
  return 1.word_shl(sh)
}

pure bit_bad_neg(v: Int) -> Int {
  return v.bit_and(7)
}

# B6: Checked arithmetic overflow & fallible recursive error propagation
pure checked_add_edge(a: Int, b: Int) -> Int {
  return a + b
}

pure checked_div_edge(a: Int, b: Int) -> Int {
  return a / b
}

pure rec_fail(depth: Int) -> Result[Int, Error] {
  if depth <= 0 {
    fail "boom-at-bottom"
  }
  let v = rec_fail(depth - 1)?
  return Ok(v + 1)
}

# B7: `taken` record-handover aliasing snapshot preservation
pure advance_state(st: State, delta: Int) -> State {
  var own = st
  own.pos += delta
  own.total += own.pos
  own.items += [delta]
  return own
}

pure snapshot_check() -> Int {
  let s0: State = { pos: 10, total: 100, items: [1, 2] }
  let snap = s0
  let s1 = advance_state(s0, 5)
  let s2 = advance_state(s1, 7)
  # snap MUST remain untouched (pos=10, total=100, len=2)
  return snap.pos * 10000 + snap.total * 10 + snap.items.len() + s2.pos + s2.total + s2.items.len()
}

# B8: Tight native loop for SIGTERM interruption responsiveness
pure spin_loop(limit: Int) -> Int {
  var i = 0
  var acc = 0
  while i < limit {
    acc = (acc + i).word_and(65535)
    i += 1
  }
  return acc
}

let cmd = args[0]
if cmd == "rec" {
  let n = args[1].parse_int()?
  print f"{sum_rec(n)}"
} else if cmd == "mutual" {
  let n = args[1].parse_int()?
  print f"{is_even(n)}:{is_odd(n)}"
} else if cmd == "dense" {
  let n = args[1].parse_int()?
  print f"{dense_ops(n)}"
} else if cmd == "dense_oob" {
  let idx = args[1].parse_int()?
  print f"{dense_oob(idx)}"
} else if cmd == "tag" {
  let d = args[1].parse_int()?
  print f"{eval_tree(build_tree(d))}"
} else if cmd == "destr" {
  let n = args[1].parse_int()?
  print f"{destructure_sum(n)}"
} else if cmd == "bits" {
  let sh = args[1].parse_int()?
  print f"{bit_ops(123456, 65280, sh)}"
} else if cmd == "bit_bad_shift" {
  let sh = args[1].parse_int()?
  print f"{bit_bad_shift(sh)}"
} else if cmd == "bit_bad_neg" {
  let v = args[1].parse_int()?
  print f"{bit_bad_neg(v)}"
} else if cmd == "add_ovf" {
  print f"{checked_add_edge(9223372036854775807, 1)}"
} else if cmd == "div_zero" {
  print f"{checked_div_edge(42, 0)}"
} else if cmd == "rec_fail" {
  let d = args[1].parse_int()?
  let v = rec_fail(d)?
  print f"{v}"
} else if cmd == "snap" {
  print f"{snapshot_check()}"
} else if cmd == "spin" {
  let n = args[1].parse_int()?
  print f"{spin_loop(n)}"
} else {
  exit 2
}
'''


def main():
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    script = WORK / "opti_suite.xsh"
    script.write_text(OPT_XSH)
    pkg = WORK / "pkg"
    pkg.mkdir()

    # 1. Package & inspect coverage
    p = subprocess.run([str(NATIVE_LEX), "package", str(script), str(pkg)], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"package failed:\n{p.stdout}\n{p.stderr}")
    compiled_txt = (pkg / "compiled.rs").read_text()
    compiled_fns = [l for l in compiled_txt.splitlines() if l.startswith("fn xsh_")]
    print(f"OptiMuzz suite packaged: {len(compiled_fns)} native functions compiled (refusals: {p.stdout.strip() or 'none'})")

    # 2. Build standalone native-opti binary
    env = dict(os.environ, XSH_NATIVE_PROGRAM=str(pkg))
    b = subprocess.run(
        ["cargo", "build", "--profile", "verification", "-p", "xsh", "--features", "native-lex", "--bin", "native-program"],
        cwd=str(XSH_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )
    if b.returncode != 0:
        raise RuntimeError(f"build native-opti failed:\n{b.stderr[-2500:]}")
    native_bin = WORK / "native-opti"
    shutil.copy2(XSH_ROOT / "target/verification/native-program", native_bin)

    # 3. 3-way differential cases: Ordinary Interpreter vs FORCE_FRAMES vs Native
    cases = [
        # B1: Recursion crossing MAX_NATIVE_STACK_DEPTH = 128
        ("B1_rec_0", ["rec", "0"]),
        ("B1_rec_1", ["rec", "1"]),
        ("B1_rec_64", ["rec", "64"]),
        ("B1_rec_127", ["rec", "127"]),
        ("B1_rec_128", ["rec", "128"]),
        ("B1_rec_129", ["rec", "129"]),
        ("B1_rec_250", ["rec", "250"]),
        ("B1_rec_500", ["rec", "500"]),
        ("B1_mutual_300", ["mutual", "300"]),
        ("B1_mutual_301", ["mutual", "301"]),
        # B2: DenseList valid + OOB fault controls
        ("B2_dense_0", ["dense", "0"]),
        ("B2_dense_100", ["dense", "100"]),
        ("B2_dense_oob_neg", ["dense_oob", "-1"]),
        ("B2_dense_oob_hi", ["dense_oob", "3"]),
        # B3: TagPayload + TagFields + binding-free PatternIf (depth crossing 128 too!)
        ("B3_tag_0", ["tag", "0"]),
        ("B3_tag_1", ["tag", "1"]),
        ("B3_tag_15", ["tag", "15"]),
        ("B3_tag_140", ["tag", "140"]),
        # B4: LetRecord & ForRecord destructuring
        ("B4_destr_0", ["destr", "0"]),
        ("B4_destr_50", ["destr", "50"]),
        # B5: Int bitwise methods valid + fault controls
        ("B5_bits_0", ["bits", "0"]),
        ("B5_bits_7", ["bits", "7"]),
        ("B5_bits_63", ["bits", "63"]),
        ("B5_bit_bad_shift_64", ["bit_bad_shift", "64"]),
        ("B5_bit_bad_shift_neg", ["bit_bad_shift", "-1"]),
        ("B5_bit_bad_neg", ["bit_bad_neg", "-5"]),
        # B6: Checked overflow + recursive Result `?` failure propagation
        ("B6_add_ovf", ["add_ovf"]),
        ("B6_div_zero", ["div_zero"]),
        ("B6_rec_fail_10", ["rec_fail", "10"]),
        ("B6_rec_fail_150", ["rec_fail", "150"]),
        # B7: `taken` record-handover aliasing snapshot preservation
        ("B7_snap", ["snap"]),
    ]

    env_interp = dict(os.environ, XSH_PREPARED_CACHE="0")
    env_frames = dict(os.environ, XSH_PREPARED_CACHE="0", XSH_INTERNAL_TEST_FORCE_FRAMES="1")
    env_native = dict(os.environ)

    def normalize_err(s: str) -> str:
        # Compare error kind/message line (ignore absolute script path prefix if embedded)
        lines = [l.strip() for l in s.splitlines() if l.strip()]
        return lines[0] if lines else ""

    report = []
    mismatches = 0
    for name, argv in cases:
        r_i = subprocess.run([str(XSH_BIN), str(script), "--"] + argv, env=env_interp, capture_output=True, text=True)
        r_f = subprocess.run([str(XSH_BIN), str(script), "--"] + argv, env=env_frames, capture_output=True, text=True)
        r_n = subprocess.run([str(native_bin)] + argv, env=env_native, capture_output=True, text=True)
        ok_rc = (r_i.returncode == r_f.returncode == r_n.returncode)
        ok_out = (r_i.stdout == r_f.stdout == r_n.stdout)
        ok_err = True
        if r_i.returncode != 0:
            ok_err = (normalize_err(r_i.stderr) == normalize_err(r_f.stderr) == normalize_err(r_n.stderr))
        passed = ok_rc and ok_out and ok_err
        if not passed:
            mismatches += 1
            print(f"MISMATCH {name}: rc=({r_i.returncode},{r_f.returncode},{r_n.returncode}) out=({r_i.stdout!r},{r_f.stdout!r},{r_n.stdout!r}) err=({normalize_err(r_i.stderr)!r},{normalize_err(r_n.stderr)!r})")
        report.append({
            "case": name,
            "rc": r_n.returncode,
            "stdout": r_n.stdout.strip(),
            "err_head": normalize_err(r_n.stderr),
            "passed": passed,
        })

    # B8: Interruption responsiveness under fast_idle rt.poll (SIGTERM delivered after 50ms)
    sig_results = {}
    for label, cmd in [
        ("interpreter", [str(XSH_BIN), str(script), "--", "spin", "50000000"]),
        ("native", [str(native_bin), "spin", "50000000"]),
    ]:
        proc = subprocess.Popen(cmd, env=env_interp if label == "interpreter" else env_native, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(0.08)
        t_sig = time.perf_counter()
        proc.send_signal(signal.SIGTERM)
        proc.wait(timeout=5)
        latency_ms = (time.perf_counter() - t_sig) * 1000.0
        sig_results[label] = {"returncode": proc.returncode, "stop_latency_ms": round(latency_ms, 2)}

    # Also measure tight-loop spin throughput (500,000 iters) interpreter vs native
    t0 = time.perf_counter()
    ri = subprocess.run([str(XSH_BIN), str(script), "--", "spin", "500000"], env=env_interp, capture_output=True, text=True)
    dt_i = (time.perf_counter() - t0) * 1000.0
    t0 = time.perf_counter()
    rn = subprocess.run([str(native_bin), "spin", "500000"], env=env_native, capture_output=True, text=True)
    dt_n = (time.perf_counter() - t0) * 1000.0
    assert ri.stdout == rn.stdout and ri.returncode == 0 and rn.returncode == 0

    summary = {
        "compiled_native_functions": len(compiled_fns),
        "total_differential_cases": len(cases),
        "mismatches": mismatches,
        "sigterm_interruption": sig_results,
        "spin_500k_ms": {"interpreter_cold": round(dt_i, 2), "native": round(dt_n, 2), "output": rn.stdout.strip()},
        "cases": report,
    }
    out_path = Path("/home/antigravity/w/lab/lab/singularity/phase4_fuzz/results.json")
    out_path.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"OptiMuzz 3-way differential validation: {len(cases) - mismatches}/{len(cases)} PASSED (mismatches={mismatches})")
    print(f"SIGTERM interruption: {sig_results}")
    print(f"spin(500k): interpreter={dt_i:.1f} ms vs native={dt_n:.1f} ms (out={rn.stdout.strip()})")
    if mismatches > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
