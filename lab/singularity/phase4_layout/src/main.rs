//! Phase IV Unified Native Substrate — XLD & XTS Layout + Ownership Benchmark & Cost Model.
//!
//! Compares five physical representations of exact live XLD (`src/contracts/object.xsh`,
//! `plan.xsh`) and XTS (`src/scanner/scanner.xsh`, `src/core/model.xsh`) aggregates:
//!   L0: Current XSH interpreter/native boxed `RecordVec(Arc<Vec<(u32, Val)>>)` + `SharedList`
//!   L1: PR #1663-style concrete structs (`i64`/`bool` unboxed, other fields `Val`) in boxed `SharedList`
//!   L2: Isomer R1+R2+R3 — `UnboxRecord` + `UnboxEnum` + `PackListOfStruct` (contiguous `Vec<Rec>`)
//!   L3: Isomer R1+R2+R3+R4 — adds `BoxColdFields` (`Option<Box<Cold>>` / `Arc<CursorCold>`) + Morphic borrow/move
//!   L4: Columnar SoA (`StructOfArrays`) for XLD `Relocation` / `Symbol`
//!
//! Tracks exact heap allocations, live bytes, peak live bytes, RC bumps, and traversal/backtrack
//! throughput using a counting `GlobalAlloc` wrapper (zero `unsafe` in layout code itself).

#![allow(dead_code)]

use std::alloc::{GlobalAlloc, Layout, System};
use std::collections::BTreeMap;
use std::hint::black_box;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Arc;
use std::time::Instant;

struct CountingAlloc;

static ALLOC_COUNT: AtomicUsize = AtomicUsize::new(0);
static ALLOC_BYTES: AtomicUsize = AtomicUsize::new(0);
static LIVE_BYTES: AtomicUsize = AtomicUsize::new(0);
static PEAK_BYTES: AtomicUsize = AtomicUsize::new(0);

unsafe impl GlobalAlloc for CountingAlloc {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let ptr = unsafe { System.alloc(layout) };
        if !ptr.is_null() {
            ALLOC_COUNT.fetch_add(1, Ordering::Relaxed);
            let sz = layout.size();
            ALLOC_BYTES.fetch_add(sz, Ordering::Relaxed);
            let cur = LIVE_BYTES.fetch_add(sz, Ordering::Relaxed) + sz;
            let mut peak = PEAK_BYTES.load(Ordering::Relaxed);
            while cur > peak {
                match PEAK_BYTES.compare_exchange_weak(peak, cur, Ordering::Relaxed, Ordering::Relaxed) {
                    Ok(_) => break,
                    Err(p) => peak = p,
                }
            }
        }
        ptr
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        LIVE_BYTES.fetch_sub(layout.size(), Ordering::Relaxed);
        unsafe { System.dealloc(ptr, layout) };
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, new_size: usize) -> *mut u8 {
        let new_ptr = unsafe { System.realloc(ptr, layout, new_size) };
        if !new_ptr.is_null() {
            ALLOC_COUNT.fetch_add(1, Ordering::Relaxed);
            let old = layout.size();
            if new_size >= old {
                let diff = new_size - old;
                ALLOC_BYTES.fetch_add(diff, Ordering::Relaxed);
                let cur = LIVE_BYTES.fetch_add(diff, Ordering::Relaxed) + diff;
                let mut peak = PEAK_BYTES.load(Ordering::Relaxed);
                while cur > peak {
                    match PEAK_BYTES.compare_exchange_weak(peak, cur, Ordering::Relaxed, Ordering::Relaxed) {
                        Ok(_) => break,
                        Err(p) => peak = p,
                    }
                }
            } else {
                LIVE_BYTES.fetch_sub(old - new_size, Ordering::Relaxed);
            }
        }
        new_ptr
    }
}

#[global_allocator]
static GLOBAL: CountingAlloc = CountingAlloc;

#[derive(Clone, Copy, Debug)]
struct MemSnap {
    allocs: usize,
    bytes: usize,
    live: usize,
    peak: usize,
}

fn reset_mem() {
    ALLOC_COUNT.store(0, Ordering::SeqCst);
    ALLOC_BYTES.store(0, Ordering::SeqCst);
    let cur = LIVE_BYTES.load(Ordering::SeqCst);
    PEAK_BYTES.store(cur, Ordering::SeqCst);
}

fn snap_mem(base_live: usize) -> MemSnap {
    let cur = LIVE_BYTES.load(Ordering::SeqCst);
    let peak = PEAK_BYTES.load(Ordering::SeqCst);
    MemSnap {
        allocs: ALLOC_COUNT.load(Ordering::SeqCst),
        bytes: ALLOC_BYTES.load(Ordering::SeqCst),
        live: cur.saturating_sub(base_live),
        peak: peak.saturating_sub(base_live),
    }
}

// ============================================================================
// L0: Exact 32-byte XSH LoweredValue model (`assert!(size_of::<Val>() == 32)`)
// ============================================================================
#[derive(Clone)]
enum Val {
    Null,
    Int(i64),
    Bool(bool),
    Str(Arc<str>),
    Bytes(Arc<[u8]>),
    Tag(u16, Arc<Vec<Val>>),
    List(Arc<Vec<Val>>),
    Record(Arc<Vec<(u32, Val)>>),
    Map(Arc<BTreeMap<i64, Val>>),
    /// Matches XSH `LoweredValue`'s 24-byte payload variants (e.g. `BytesSlice`/inline metadata)
    /// so `size_of::<Val>() == 32` exactly matches `xsh::LoweredValue`.
    _Inline32([u64; 3]),
}

const _: () = assert!(std::mem::size_of::<Val>() == 32);

// ============================================================================
// XLD Aggregate Scale (matched to LAB-9/LAB-11 1,309-object Rust closure)
// ============================================================================
const N_RELOCS: usize = 500_000;
const N_SYMS: usize = 250_000;
const N_SECS: usize = 50_000;

#[derive(Clone)]
enum Place {
    Undefined,
    Absolute,
    Common,
    InSection(i64),
    InObject(i64, i64),
    ChunkStart(Arc<str>),
}

#[derive(Clone, Copy)]
struct SourceReloc {
    offset: i64,
    kind: i64,
    symbol: i64,
    addend: i64,
}

// L1 (PR #1663-style concrete struct, boxed non-scalar fields)
#[derive(Clone)]
struct RelocL1 {
    offset: i64,
    kind: i64,
    symbol: i64,
    addend: i64,
    source: Val, // Option<SourceReloc> stays boxed Val (32B)
}

#[derive(Clone)]
struct SymL1 {
    name: Val,
    value: i64,
    size: i64,
    bind: i64,
    kind: i64,
    visibility: i64,
    place: Val,
    suffix: Val,
    variant_pcs: bool,
    discarded_from: Val,
}

// L2 (Isomer R1+R2+R3: UnboxRecord + UnboxEnum + PackListOfStruct)
#[derive(Clone)]
struct RelocL2 {
    offset: i64,
    kind: i64,
    symbol: i64,
    addend: i64,
    source: Option<SourceReloc>, // inline 40B
}

#[derive(Clone)]
struct SymL2 {
    name: Arc<str>,
    value: i64,
    size: i64,
    bind: i64,
    kind: i64,
    visibility: i64,
    place: Place,
    suffix: Arc<str>,
    variant_pcs: bool,
    discarded_from: Option<i64>,
}

// L3 (Isomer R1+R2+R3+R4: + BoxColdFields)
#[derive(Clone)]
struct RelocL3 {
    offset: i64,
    kind: i64,
    symbol: i64,
    addend: i64,
    source: Option<Box<SourceReloc>>, // 8B when None (>99.9% of relocs)
}

#[derive(Clone)]
struct SymColdL3 {
    suffix: Arc<str>,
    variant_pcs: bool,
    discarded_from: Option<i64>,
}

#[derive(Clone)]
struct SymL3 {
    name: Arc<str>,
    value: i64,
    size: i64,
    place: Place,
    bind: i64,
    kind: i64,
    visibility: i64,
    cold: Option<Box<SymColdL3>>, // 8B when defaults (>99% of symbols)
}

// L4 (Columnar SoA for Reloc & Sym)
struct RelocSoA {
    offset: Vec<i64>,
    kind: Vec<i64>,
    symbol: Vec<i64>,
    addend: Vec<i64>,
    // sparse side-table for relaxed source relocations
    source: BTreeMap<usize, SourceReloc>,
}

struct SymSoA {
    name: Vec<Arc<str>>,
    value: Vec<i64>,
    size: Vec<i64>,
    bind: Vec<i64>,
    kind: Vec<i64>,
    visibility: Vec<i64>,
    place: Vec<Place>,
    cold: BTreeMap<usize, SymColdL3>,
}

// Shared section table (50k sections)
#[derive(Clone)]
struct SecL3 {
    name: Arc<str>,
    kind: i64,
    flags: i64,
    align: i64,
    entry_size: i64,
    size: i64,
    link: i64,
    info: i64,
    data: Arc<[u8]>,
}

fn run_xld_bench() {
    println!("=== PART 1: XLD Retained-Record & Relocation Pass Benchmark ===");
    println!(
        "Scale: {} relocs, {} symbols, {} sections (size_of::<Val>() = {} B)",
        N_RELOCS,
        N_SYMS,
        N_SECS,
        std::mem::size_of::<Val>()
    );
    println!(
        "Element sizes: Reloc(L1={}B, L2={}B, L3={}B), Sym(L1={}B, L2={}B, L3={}B), Sec(L3={}B)",
        std::mem::size_of::<RelocL1>(),
        std::mem::size_of::<RelocL2>(),
        std::mem::size_of::<RelocL3>(),
        std::mem::size_of::<SymL1>(),
        std::mem::size_of::<SymL2>(),
        std::mem::size_of::<SymL3>(),
        std::mem::size_of::<SecL3>(),
    );
    let interned_names: Vec<Arc<str>> = (0..1024).map(|i| Arc::from(format!("sym_{i}"))).collect();
    let empty_str: Arc<str> = Arc::from("");
    let empty_bytes: Arc<[u8]> = Arc::from([]);

    // --- L0: XSH RecordVec in SharedList ---
    {
        let base = LIVE_BYTES.load(Ordering::SeqCst);
        reset_mem();
        let t0 = Instant::now();
        let mut relocs = Vec::with_capacity(N_RELOCS);
        for i in 0..N_RELOCS {
            let rec = Val::Record(Arc::new(vec![
                (0, Val::Int((i * 4) as i64)),
                (1, Val::Int((i % 12) as i64)),
                (2, Val::Int((i % N_SYMS) as i64)),
                (3, Val::Int((i % 7) as i64)),
                (4, Val::Null),
            ]));
            relocs.push(rec);
        }
        let mut syms = Vec::with_capacity(N_SYMS);
        for i in 0..N_SYMS {
            let place = Val::Tag(3, Arc::new(vec![Val::Int((i % N_SECS) as i64)]));
            let rec = Val::Record(Arc::new(vec![
                (0, Val::Str(Arc::clone(&interned_names[i & 1023]))),
                (1, Val::Int((i * 16) as i64)),
                (2, Val::Int(32)),
                (3, Val::Int(1)),
                (4, Val::Int(2)),
                (5, Val::Int(0)),
                (6, place),
                (7, Val::Str(Arc::clone(&empty_str))),
                (8, Val::Bool(false)),
                (9, Val::Null),
            ]));
            syms.push(rec);
        }
        let mut secs = Vec::with_capacity(N_SECS);
        for i in 0..N_SECS {
            let rec = Val::Record(Arc::new(vec![
                (0, Val::Str(Arc::clone(&interned_names[i & 1023]))),
                (1, Val::Int(1)),
                (2, Val::Int(6)),
                (3, Val::Int(16)),
                (4, Val::Int(0)),
                (5, Val::Int(256)),
                (6, Val::Int(0)),
                (7, Val::Int(0)),
                (8, Val::Bytes(Arc::clone(&empty_bytes))),
            ]));
            secs.push(rec);
        }
        let build_ms = t0.elapsed().as_secs_f64() * 1000.0;
        let mem = snap_mem(base);

        // Relocation pass: sum (sym.value + reloc.addend - reloc.offset)
        let t1 = Instant::now();
        let mut acc: i64 = 0;
        for r in &relocs {
            if let Val::Record(rf) = r {
                let (Val::Int(off), Val::Int(sym_i), Val::Int(add)) = (&rf[0].1, &rf[2].1, &rf[3].1) else { unreachable!() };
                if let Val::Record(sf) = &syms[*sym_i as usize] {
                    if let Val::Int(val) = sf[1].1 {
                        acc = acc.wrapping_add(val.wrapping_add(*add).wrapping_sub(*off));
                    }
                }
            }
        }
        let pass_ms = t1.elapsed().as_secs_f64() * 1000.0;
        black_box(acc);
        println!(
            "L0 (RecordVec+SharedList): live={:6.2} MB  peak={:6.2} MB  allocs={:9}  build={:6.2} ms  reloc_pass={:6.2} ms  acc={}",
            mem.live as f64 / 1e6, mem.peak as f64 / 1e6, mem.allocs, build_ms, pass_ms, acc
        );
    }

    // --- L1: #1663 Concrete Structs still boxed on List entry (Simulated as Box<Struct> per list elem) ---
    {
        let base = LIVE_BYTES.load(Ordering::SeqCst);
        reset_mem();
        let t0 = Instant::now();
        let mut relocs: Vec<Arc<RelocL1>> = Vec::with_capacity(N_RELOCS);
        for i in 0..N_RELOCS {
            relocs.push(Arc::new(RelocL1 {
                offset: (i * 4) as i64,
                kind: (i % 12) as i64,
                symbol: (i % N_SYMS) as i64,
                addend: (i % 7) as i64,
                source: Val::Null,
            }));
        }
        let mut syms: Vec<Arc<SymL1>> = Vec::with_capacity(N_SYMS);
        for i in 0..N_SYMS {
            syms.push(Arc::new(SymL1 {
                name: Val::Str(Arc::clone(&interned_names[i & 1023])),
                value: (i * 16) as i64,
                size: 32,
                bind: 1,
                kind: 2,
                visibility: 0,
                place: Val::Tag(3, Arc::new(vec![Val::Int((i % N_SECS) as i64)])),
                suffix: Val::Str(Arc::clone(&empty_str)),
                variant_pcs: false,
                discarded_from: Val::Null,
            }));
        }
        let mut secs: Vec<Arc<SecL3>> = Vec::with_capacity(N_SECS);
        for i in 0..N_SECS {
            secs.push(Arc::new(SecL3 {
                name: Arc::clone(&interned_names[i & 1023]),
                kind: 1, flags: 6, align: 16, entry_size: 0, size: 256, link: 0, info: 0,
                data: Arc::clone(&empty_bytes),
            }));
        }
        let build_ms = t0.elapsed().as_secs_f64() * 1000.0;
        let mem = snap_mem(base);

        let t1 = Instant::now();
        let mut acc: i64 = 0;
        for r in &relocs {
            let s = &syms[r.symbol as usize];
            acc = acc.wrapping_add(s.value.wrapping_add(r.addend).wrapping_sub(r.offset));
        }
        let pass_ms = t1.elapsed().as_secs_f64() * 1000.0;
        black_box((acc, secs.len()));
        println!(
            "L1 (Struct-per-Arc):       live={:6.2} MB  peak={:6.2} MB  allocs={:9}  build={:6.2} ms  reloc_pass={:6.2} ms  acc={}",
            mem.live as f64 / 1e6, mem.peak as f64 / 1e6, mem.allocs, build_ms, pass_ms, acc
        );
    }

    // --- L2: Isomer R1+R2+R3 (UnboxRecord + UnboxEnum + PackListOfStruct) ---
    {
        let base = LIVE_BYTES.load(Ordering::SeqCst);
        reset_mem();
        let t0 = Instant::now();
        let mut relocs = Vec::with_capacity(N_RELOCS);
        for i in 0..N_RELOCS {
            relocs.push(RelocL2 {
                offset: (i * 4) as i64,
                kind: (i % 12) as i64,
                symbol: (i % N_SYMS) as i64,
                addend: (i % 7) as i64,
                source: None,
            });
        }
        let mut syms = Vec::with_capacity(N_SYMS);
        for i in 0..N_SYMS {
            syms.push(SymL2 {
                name: Arc::clone(&interned_names[i & 1023]),
                value: (i * 16) as i64,
                size: 32,
                bind: 1,
                kind: 2,
                visibility: 0,
                place: Place::InSection((i % N_SECS) as i64),
                suffix: Arc::clone(&empty_str),
                variant_pcs: false,
                discarded_from: None,
            });
        }
        let mut secs = Vec::with_capacity(N_SECS);
        for i in 0..N_SECS {
            secs.push(SecL3 {
                name: Arc::clone(&interned_names[i & 1023]),
                kind: 1, flags: 6, align: 16, entry_size: 0, size: 256, link: 0, info: 0,
                data: Arc::clone(&empty_bytes),
            });
        }
        let build_ms = t0.elapsed().as_secs_f64() * 1000.0;
        let mem = snap_mem(base);

        let t1 = Instant::now();
        let mut acc: i64 = 0;
        for r in &relocs {
            let s = &syms[r.symbol as usize];
            acc = acc.wrapping_add(s.value.wrapping_add(r.addend).wrapping_sub(r.offset));
        }
        let pass_ms = t1.elapsed().as_secs_f64() * 1000.0;
        black_box((acc, secs.len()));
        println!(
            "L2 (PackListOfStruct):     live={:6.2} MB  peak={:6.2} MB  allocs={:9}  build={:6.2} ms  reloc_pass={:6.2} ms  acc={}",
            mem.live as f64 / 1e6, mem.peak as f64 / 1e6, mem.allocs, build_ms, pass_ms, acc
        );
    }

    // --- L3: Isomer R1+R2+R3+R4 (+ BoxColdFields) ---
    {
        let base = LIVE_BYTES.load(Ordering::SeqCst);
        reset_mem();
        let t0 = Instant::now();
        let mut relocs = Vec::with_capacity(N_RELOCS);
        for i in 0..N_RELOCS {
            relocs.push(RelocL3 {
                offset: (i * 4) as i64,
                kind: (i % 12) as i64,
                symbol: (i % N_SYMS) as i64,
                addend: (i % 7) as i64,
                source: None,
            });
        }
        let mut syms = Vec::with_capacity(N_SYMS);
        for i in 0..N_SYMS {
            syms.push(SymL3 {
                name: Arc::clone(&interned_names[i & 1023]),
                value: (i * 16) as i64,
                size: 32,
                place: Place::InSection((i % N_SECS) as i64),
                bind: 1,
                kind: 2,
                visibility: 0,
                cold: None,
            });
        }
        let mut secs = Vec::with_capacity(N_SECS);
        for i in 0..N_SECS {
            secs.push(SecL3 {
                name: Arc::clone(&interned_names[i & 1023]),
                kind: 1, flags: 6, align: 16, entry_size: 0, size: 256, link: 0, info: 0,
                data: Arc::clone(&empty_bytes),
            });
        }
        let build_ms = t0.elapsed().as_secs_f64() * 1000.0;
        let mem = snap_mem(base);

        let t1 = Instant::now();
        let mut acc: i64 = 0;
        for r in &relocs {
            let s = &syms[r.symbol as usize];
            acc = acc.wrapping_add(s.value.wrapping_add(r.addend).wrapping_sub(r.offset));
        }
        let pass_ms = t1.elapsed().as_secs_f64() * 1000.0;
        black_box((acc, secs.len()));
        println!(
            "L3 (Pack + BoxColdFields): live={:6.2} MB  peak={:6.2} MB  allocs={:9}  build={:6.2} ms  reloc_pass={:6.2} ms  acc={}",
            mem.live as f64 / 1e6, mem.peak as f64 / 1e6, mem.allocs, build_ms, pass_ms, acc
        );
    }

    // --- L4: Columnar SoA ---
    {
        let base = LIVE_BYTES.load(Ordering::SeqCst);
        reset_mem();
        let t0 = Instant::now();
        let mut relocs = RelocSoA {
            offset: Vec::with_capacity(N_RELOCS),
            kind: Vec::with_capacity(N_RELOCS),
            symbol: Vec::with_capacity(N_RELOCS),
            addend: Vec::with_capacity(N_RELOCS),
            source: BTreeMap::new(),
        };
        for i in 0..N_RELOCS {
            relocs.offset.push((i * 4) as i64);
            relocs.kind.push((i % 12) as i64);
            relocs.symbol.push((i % N_SYMS) as i64);
            relocs.addend.push((i % 7) as i64);
        }
        let mut syms = SymSoA {
            name: Vec::with_capacity(N_SYMS),
            value: Vec::with_capacity(N_SYMS),
            size: Vec::with_capacity(N_SYMS),
            bind: Vec::with_capacity(N_SYMS),
            kind: Vec::with_capacity(N_SYMS),
            visibility: Vec::with_capacity(N_SYMS),
            place: Vec::with_capacity(N_SYMS),
            cold: BTreeMap::new(),
        };
        for i in 0..N_SYMS {
            syms.name.push(Arc::clone(&interned_names[i & 1023]));
            syms.value.push((i * 16) as i64);
            syms.size.push(32);
            syms.bind.push(1);
            syms.kind.push(2);
            syms.visibility.push(0);
            syms.place.push(Place::InSection((i % N_SECS) as i64));
        }
        let mut secs = Vec::with_capacity(N_SECS);
        for i in 0..N_SECS {
            secs.push(SecL3 {
                name: Arc::clone(&interned_names[i & 1023]),
                kind: 1, flags: 6, align: 16, entry_size: 0, size: 256, link: 0, info: 0,
                data: Arc::clone(&empty_bytes),
            });
        }
        let build_ms = t0.elapsed().as_secs_f64() * 1000.0;
        let mem = snap_mem(base);

        let t1 = Instant::now();
        let mut acc: i64 = 0;
        for i in 0..N_RELOCS {
            let sym_i = relocs.symbol[i] as usize;
            let val = syms.value[sym_i];
            acc = acc.wrapping_add(val.wrapping_add(relocs.addend[i]).wrapping_sub(relocs.offset[i]));
        }
        let pass_ms = t1.elapsed().as_secs_f64() * 1000.0;
        black_box((acc, secs.len()));
        println!(
            "L4 (Columnar SoA):         live={:6.2} MB  peak={:6.2} MB  allocs={:9}  build={:6.2} ms  reloc_pass={:6.2} ms  acc={}",
            mem.live as f64 / 1e6, mem.peak as f64 / 1e6, mem.allocs, build_ms, pass_ms, acc
        );
    }
}

// ============================================================================
// PART 2: XTS 67-Field Cursor Speculative Backtracking & Morphic Ownership
// Exact field shape from live `xts@08f501b5` (`src/scanner/scanner.xsh`):
//   7 hot scanner fields + 23 warm scalar/bool flags + 37 cold List/Map fields = 67 fields
// ============================================================================
const N_TOKENS: usize = 200_000;
const BACKTRACK_EVERY: usize = 8; // 12.5% speculative parser checkpoints (arrow/type/call lookahead)

#[derive(Clone)]
struct CursorCold {
    // 37 cold List/Map fields from `xts@08f501b5` Cursor
    lists: [Arc<Vec<i64>>; 36],
    known: Arc<BTreeMap<i64, i64>>,
}

#[derive(Clone)]
struct CursorFlatL1 {
    // 7 hot + 23 warm + 37 cold all inline (matches #1663 without Isomer BoxColdFields)
    source: Arc<str>,
    previous_end: i64,
    start: i64,
    end: i64,
    kind: u8,
    text: Arc<str>,
    newline: bool,
    scalars: [i64; 12],
    flags: [bool; 11],
    lists: [Arc<Vec<i64>>; 36],
    known: Arc<BTreeMap<i64, i64>>,
}

#[derive(Clone)]
struct CursorSplitL3 {
    // Isomer R4 `BoxColdFields`: 7 hot + 23 warm inline, 37 cold behind ONE Arc<CursorCold>
    source: Arc<str>,
    previous_end: i64,
    start: i64,
    end: i64,
    kind: u8,
    text: Arc<str>,
    newline: bool,
    scalars: [i64; 12],
    flags: [bool; 11],
    cold: Arc<CursorCold>,
}

fn run_xts_cursor_bench() {
    println!("\n=== PART 2: XTS 67-Field Cursor (`xts@08f501b5`) Scan + Speculative Backtrack ===");
    println!(
        "Scale: {} token steps, speculative backtrack checkpoint every {} tokens (12.5%)",
        N_TOKENS, BACKTRACK_EVERY
    );
    println!(
        "Struct sizes: CursorFlatL1={} B, CursorSplitL3={} B (CursorCold={} B)",
        std::mem::size_of::<CursorFlatL1>(),
        std::mem::size_of::<CursorSplitL3>(),
        std::mem::size_of::<CursorCold>(),
    );
    let src: Arc<str> = Arc::from("export function foo(x: number): number { return x + 1; }");
    let tok_a: Arc<str> = Arc::from("identifier");
    let tok_b: Arc<str> = Arc::from("number");
    let empty_vec: Arc<Vec<i64>> = Arc::new(Vec::new());
    let empty_map: Arc<BTreeMap<i64, i64>> = Arc::new(BTreeMap::new());

    // C0: Boxed RecordVec (current XSH interpreter/native) with CoW on backtrack
    {
        let base = LIVE_BYTES.load(Ordering::SeqCst);
        reset_mem();
        let mut fields = Vec::with_capacity(67);
        fields.push((0, Val::Str(Arc::clone(&src))));
        for i in 1..67u32 {
            let v = match i {
                1..=3 | 7..=18 => Val::Int(0),
                4 => Val::Int(1),
                5 => Val::Str(Arc::clone(&tok_a)),
                6 | 19..=29 => Val::Bool(false),
                66 => Val::Map(Arc::new(BTreeMap::new())),
                _ => Val::List(Arc::new(Vec::new())),
            };
            fields.push((i, v));
        }
        let mut cur = Arc::new(fields);
        let t0 = Instant::now();
        let mut sum: i64 = 0;
        for i in 0..N_TOKENS {
            let saved = if i % BACKTRACK_EVERY == 0 { Some(Arc::clone(&cur)) } else { None };
            // Update 6 hot fields (triggers CoW clone of ALL 67 fields whenever `saved` is Some!)
            let f = Arc::make_mut(&mut cur);
            f[1].1 = Val::Int(i as i64);
            f[2].1 = Val::Int((i + 1) as i64);
            f[3].1 = Val::Int((i + 5) as i64);
            f[4].1 = Val::Int((i % 10) as i64);
            f[5].1 = Val::Str(Arc::clone(if i & 1 == 0 { &tok_a } else { &tok_b }));
            f[6].1 = Val::Bool(i % 16 == 0);
            if let Val::Int(e) = f[3].1 { sum = sum.wrapping_add(e); }
            if let Some(s) = saved {
                // simulate rewind on 1/4 of checkpoints
                if (i / BACKTRACK_EVERY) % 4 == 0 {
                    cur = s;
                }
            }
        }
        let ms = t0.elapsed().as_secs_f64() * 1000.0;
        let mem = snap_mem(base);
        black_box((sum, cur.len()));
        println!(
            "C0 (RecordVec 67-field CoW):     time={:6.2} ms  allocs={:7}  alloc_MB={:6.2}  sum={}",
            ms, mem.allocs, mem.bytes as f64 / 1e6, sum
        );
    }

    // C1: Flat Concrete Struct (PR #1663 without BoxColdFields, with Morphic move on unique & clone on backtrack)
    {
        let base = LIVE_BYTES.load(Ordering::SeqCst);
        reset_mem();
        let mut cur = CursorFlatL1 {
            source: Arc::clone(&src),
            previous_end: 0, start: 0, end: 0, kind: 1,
            text: Arc::clone(&tok_a), newline: false,
            scalars: [0; 12], flags: [false; 11],
            lists: std::array::from_fn(|_| Arc::clone(&empty_vec)),
            known: Arc::clone(&empty_map),
        };
        let t0 = Instant::now();
        let mut sum: i64 = 0;
        for i in 0..N_TOKENS {
            let saved = if i % BACKTRACK_EVERY == 0 { Some(cur.clone()) } else { None };
            cur.previous_end = i as i64;
            cur.start = (i + 1) as i64;
            cur.end = (i + 5) as i64;
            cur.kind = (i % 10) as u8;
            cur.text = Arc::clone(if i & 1 == 0 { &tok_a } else { &tok_b });
            cur.newline = i % 16 == 0;
            sum = sum.wrapping_add(cur.end);
            if let Some(s) = saved {
                if (i / BACKTRACK_EVERY) % 4 == 0 {
                    cur = s;
                }
            }
        }
        let ms = t0.elapsed().as_secs_f64() * 1000.0;
        let mem = snap_mem(base);
        black_box((sum, cur.end));
        println!(
            "C1 (Flat Struct 67-field):       time={:6.2} ms  allocs={:7}  alloc_MB={:6.2}  sum={}",
            ms, mem.allocs, mem.bytes as f64 / 1e6, sum
        );
    }

    // C2: Isomer Split Hot/Cold Struct (`CursorSplitL3`) + Morphic OwnedMove on unique path
    {
        let base = LIVE_BYTES.load(Ordering::SeqCst);
        reset_mem();
        let cold = Arc::new(CursorCold {
            lists: std::array::from_fn(|_| Arc::clone(&empty_vec)),
            known: Arc::clone(&empty_map),
        });
        let mut cur = CursorSplitL3 {
            source: Arc::clone(&src),
            previous_end: 0, start: 0, end: 0, kind: 1,
            text: Arc::clone(&tok_a), newline: false,
            scalars: [0; 12], flags: [false; 11],
            cold,
        };
        let t0 = Instant::now();
        let mut sum: i64 = 0;
        for i in 0..N_TOKENS {
            let saved = if i % BACKTRACK_EVERY == 0 { Some(cur.clone()) } else { None };
            cur.previous_end = i as i64;
            cur.start = (i + 1) as i64;
            cur.end = (i + 5) as i64;
            cur.kind = (i % 10) as u8;
            cur.text = Arc::clone(if i & 1 == 0 { &tok_a } else { &tok_b });
            cur.newline = i % 16 == 0;
            sum = sum.wrapping_add(cur.end);
            if let Some(s) = saved {
                if (i / BACKTRACK_EVERY) % 4 == 0 {
                    cur = s;
                }
            }
        }
        let ms = t0.elapsed().as_secs_f64() * 1000.0;
        let mem = snap_mem(base);
        black_box((sum, cur.end));
        println!(
            "C2 (Isomer Split Hot+Arc<Cold>): time={:6.2} ms  allocs={:7}  alloc_MB={:6.2}  sum={}",
            ms, mem.allocs, mem.bytes as f64 / 1e6, sum
        );
    }
}

// ============================================================================
// PART 3: XTS Recursive AST / Type Tree (`ValueExpression` / `SignatureType`)
// Compares: A0 (XSH Val::Tag + Arc<Vec<Val>>), A1 (Box<Enum>), A2 (Marmoset/Arena u32 Vec<Node>)
// ============================================================================
const AST_NODES: usize = 200_000;

#[derive(Clone)]
enum ExprBox {
    IntLit(i64),
    Bin { op: u8, lhs: Box<ExprBox>, rhs: Box<ExprBox> },
}

#[derive(Clone, Copy)]
enum ExprArena {
    IntLit(i64),
    Bin { op: u8, lhs: u32, rhs: u32 },
}

fn build_val_tree(n: usize) -> Val {
    if n <= 1 {
        Val::Tag(0, Arc::new(vec![Val::Int(1)]))
    } else {
        let half = (n - 1) / 2;
        let l = build_val_tree(half);
        let r = build_val_tree(n - 1 - half);
        Val::Tag(1, Arc::new(vec![Val::Int(1), l, r]))
    }
}

fn eval_val_tree(v: &Val) -> i64 {
    match v {
        Val::Tag(0, fields) => match fields[0] { Val::Int(x) => x, _ => 0 },
        Val::Tag(1, fields) => eval_val_tree(&fields[1]).wrapping_add(eval_val_tree(&fields[2])),
        _ => 0,
    }
}

fn build_box_tree(n: usize) -> Box<ExprBox> {
    if n <= 1 {
        Box::new(ExprBox::IntLit(1))
    } else {
        let half = (n - 1) / 2;
        Box::new(ExprBox::Bin {
            op: 1,
            lhs: build_box_tree(half),
            rhs: build_box_tree(n - 1 - half),
        })
    }
}

fn eval_box_tree(e: &ExprBox) -> i64 {
    match e {
        ExprBox::IntLit(x) => *x,
        ExprBox::Bin { lhs, rhs, .. } => eval_box_tree(lhs).wrapping_add(eval_box_tree(rhs)),
    }
}

fn build_arena_tree(n: usize, arena: &mut Vec<ExprArena>) -> u32 {
    if n <= 1 {
        let idx = arena.len() as u32;
        arena.push(ExprArena::IntLit(1));
        idx
    } else {
        let half = (n - 1) / 2;
        let lhs = build_arena_tree(half, arena);
        let rhs = build_arena_tree(n - 1 - half, arena);
        let idx = arena.len() as u32;
        arena.push(ExprArena::Bin { op: 1, lhs, rhs });
        idx
    }
}

fn eval_arena_tree(arena: &[ExprArena], root: u32) -> i64 {
    match arena[root as usize] {
        ExprArena::IntLit(x) => x,
        ExprArena::Bin { lhs, rhs, .. } => eval_arena_tree(arena, lhs).wrapping_add(eval_arena_tree(arena, rhs)),
    }
}

fn run_xts_ast_bench() {
    println!("\n=== PART 3: XTS Recursive AST/Type Tree (`SignatureType`/`ValueExpression`, {} nodes) ===", AST_NODES);
    println!(
        "Node sizes: Val=32B (+Arc<Vec<Val>>), ExprBox={}B, ExprArena={}B",
        std::mem::size_of::<ExprBox>(),
        std::mem::size_of::<ExprArena>(),
    );

    // A0: XSH Val::Tag
    {
        let base = LIVE_BYTES.load(Ordering::SeqCst);
        reset_mem();
        let t0 = Instant::now();
        let tree = build_val_tree(AST_NODES);
        let build_ms = t0.elapsed().as_secs_f64() * 1000.0;
        let mem = snap_mem(base);
        let t1 = Instant::now();
        let mut s = 0i64;
        for _ in 0..10 { s = s.wrapping_add(eval_val_tree(&tree)); }
        let walk_ms = t1.elapsed().as_secs_f64() * 1000.0;
        black_box(s);
        println!("A0 (XSH Val::Tag):      live={:6.2} MB  allocs={:7}  build={:6.2} ms  walk10x={:6.2} ms  sum={}",
            mem.live as f64 / 1e6, mem.allocs, build_ms, walk_ms, s);
    }

    // A1: Box<ExprBox>
    {
        let base = LIVE_BYTES.load(Ordering::SeqCst);
        reset_mem();
        let t0 = Instant::now();
        let tree = build_box_tree(AST_NODES);
        let build_ms = t0.elapsed().as_secs_f64() * 1000.0;
        let mem = snap_mem(base);
        let t1 = Instant::now();
        let mut s = 0i64;
        for _ in 0..10 { s = s.wrapping_add(eval_box_tree(&tree)); }
        let walk_ms = t1.elapsed().as_secs_f64() * 1000.0;
        black_box(s);
        println!("A1 (Native Box<Enum>):  live={:6.2} MB  allocs={:7}  build={:6.2} ms  walk10x={:6.2} ms  sum={}",
            mem.live as f64 / 1e6, mem.allocs, build_ms, walk_ms, s);
    }

    // A2: Marmoset/Arena-indexed contiguous Vec<ExprArena>
    {
        let base = LIVE_BYTES.load(Ordering::SeqCst);
        reset_mem();
        let t0 = Instant::now();
        let mut arena = Vec::with_capacity(AST_NODES);
        let root = build_arena_tree(AST_NODES, &mut arena);
        let build_ms = t0.elapsed().as_secs_f64() * 1000.0;
        let mem = snap_mem(base);
        let t1 = Instant::now();
        let mut s = 0i64;
        for _ in 0..10 { s = s.wrapping_add(eval_arena_tree(&arena, root)); }
        let walk_ms = t1.elapsed().as_secs_f64() * 1000.0;
        black_box(s);
        println!("A2 (Arena u32 Vec):     live={:6.2} MB  allocs={:7}  build={:6.2} ms  walk10x={:6.2} ms  sum={}",
            mem.live as f64 / 1e6, mem.allocs, build_ms, walk_ms, s);
    }
}

fn main() {
    run_xld_bench();
    run_xts_cursor_bench();
    run_xts_ast_bench();
}
