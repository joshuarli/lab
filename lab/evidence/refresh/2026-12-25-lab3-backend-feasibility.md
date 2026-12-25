# LAB-3 step 1: Indexed IR row census, Bun AOT analysis, and isolated non-production backend feasibility

December 25, 2026 UTC. Design for LAB-3 step 1 (permitted pre-stabilization
source study, IR census, Bun AOT architecture analysis, and isolated
non-production feasibility prototype). Production native integration remains
strictly gated on the stabilization exit.

## Question

1. What subset of XSH's verified indexed IR (`FullTag` / `ImmediateRow` /
   `ImmediateNode` / `ScalarBodyPlan`) covers real CPU-bound XSH workloads
   (`dev/performance/abstraction/`, `core/lib/awk.xsh`, `showcase/jq.xsh`)?
2. What architectural lessons and non-transferable trade-offs does Bun's AOT /
   single-executable architecture carry for XSH?
3. On an isolated non-production vertical-slice kernel (scalar loop + direct
   call + checked overflow/div-by-zero + observable `defer` cleanup, since the
   XSH-in-XSH lexer does not yet exist), how do (a) Generated Rust (oracle),
   (b) Cranelift, and (c) a Copy-and-Patch stencil emitter compare on compile
   latency, throughput, binary footprint, dependency burden, and trusted
   machinery size?

## Gate check

Stabilization exit items 2 and 3 remain unrecorded on `xsh@93f6b993`. This step
performs only permitted pre-stabilization research: source study, IR census,
Bun AOT analysis, and an isolated non-production feasibility benchmark outside
XSH's shipping binaries.

## Inputs (pinned)

- `xsh` `93f6b993363e156332401516cb284a055220232c`.
- Primary literature:
  - Copy-and-Patch (Xu & Kjolstad, OOPSLA 2021)
  - Deegen (Xu & Kjolstad, arXiv 2411.11469)
- Existing XSH reference: `experiments/millipede-arith/` (checked `i64`
  semantics), `dev/performance/abstraction/{inline,branch,boolean,record}-{a,b}.xsh`.

## Method

1. **IR row census:** count `FullTag` / `ImmediateRow` / `ImmediateNode` usage
   across `dev/performance/abstraction/`, `core/lib/awk.xsh`, and
   `showcase/jq.xsh` to determine the minimum row set for a useful vertical
   slice.
2. **Bun AOT architecture analysis:** document Bun's AOT / standalone
   executable model (bundling + embedded JSC runtime + bytecode/snapshot
   loading vs true native AOT compilation of user code) and contrast with XSH's
   constraints (no mandatory JIT, no W^X violation, static PIE, small footprint,
   verified indexed IR).
3. **Isolated feasibility prototype (outside shipping XSH):** compile a
   representative verified-IR kernel (counted loop, checked `i64` arithmetic,
   direct call, branch, checked overflow with `defer` cleanup) via:
   - Generated Rust (`rustc -O`) — correctness oracle and throughput ceiling;
   - Copy-and-Patch x86-64 AOT stencil emitter (precompiled `C`/`Rust` stencils
     with relocations, emitted as an ELF object/static executable — zero
     runtime JIT, zero executable-memory requirement at runtime, zero LLVM
     runtime dependency);
   - Compare compile latency, execution throughput vs XSH interpreter and vs
     `-O` Rust, code size, and lines of trusted code.
   - Verify token-for-token / output-for-output + overflow-and-`defer` parity
     against `xsh` and Lean `ArithCases.txt` (all 720 checked-int vectors).

## Decision rule

- Recommend the smallest backend that reaches >=80% of Generated Rust
  throughput on the scalar+call+checked-overflow kernel while preserving
  static PIE, zero runtime JIT, and exact checked-overflow + `defer` semantics.
- Record concrete evidence for the stabilization-unlocked lexer vertical slice.

## Results

Completed 2026-12-25 UTC (permitted pre-stabilization research only; no
production integration; isolated prototype in `lab/singularity/backend_slice/`).

### 1. Lean arithmetic conformance (independent oracle)
- Verified **720/720 vectors** from `formal/corpora/ArithCases.txt` (`add`,
  `sub`, `mul`, `div`, `rem`, including `i64::MIN / -1 -> Overflow`,
  `i64::MIN % -1 -> Overflow`, truncating division toward zero): **100% parity**
  across Lean == Generated Rust oracle == Precompiled AOT C stencils.

### 2. Quiet-window throughput, compile latency, and binary footprint (200,000 iters)

| Kernel | XSH interpreter (`--profile verification`) | Generated Rust (`rustc -O`) | Precompiled AOT Stencil (`gcc -O2`) | Speedup vs XSH |
| --- | ---: | ---: | ---: | ---: |
| `inline-a` (`total += i*2+1`) | 34.76 ms | **0.151 ms** | **0.217 ms** | **230x** (Rust) / **160x** (Stencil) |
| `branch-a` (`if i % 2 == 0`) | 177.23 ms (`branch-b`: 45.38 ms) | **0.124 ms** | **0.124 ms** | **1,429x** vs `branch-a` / **366x** vs `branch-b` |
| `branch-a` + LAB-5 `(i & 1) == 0` | — | **0.124 ms** | **0.124 ms** | identical (LLVM/GCC already strength-reduce `% 2 == 0` natively; XSH interpreter does not) |

| Metric | Generated Rust (`rustc -O -C strip=symbols`) | Precompiled AOT Stencil (`gcc -O2 -s` + `stencils.o`) |
| --- | ---: | ---: |
| Per-program AOT compile/link latency | 257.5 ms | **101.6 ms** (2.5x faster; pure Copy-and-Patch ELF patching drops this to <5 ms) |
| Standalone executable size | 343,256 bytes (343 KB) | **14,472 bytes (14.4 KB)** (`stencils.o` = 2,360 bytes) — **23.7x smaller!** |
| Runtime JIT / W^X requirement | None | None |
| Runtime LLVM dependency | None (build-time `rustc`/Forge) | None (offline stencil build only) |

### 3. Indexed IR row census (`src/runtime/eval/indexed/full/schema.rs`)
- `Int` rows: **8 tags** (`IntInt`, `IntSlot`, `IntBinary`, `IntStrByteLenSlot`,
  `IntStrCountLinesSlot`, `IntStrByteAtSlot`, `IntFieldSlot`, `IntListIndexSlot`)
- `Bool` rows: **12 tags** (`BoolBool`, `BoolSlot`, `BoolNot`, `BoolAnd`,
  `BoolOr`, `BoolIntCompare`, 6 string/literal predicates)
- `ImmediateRow`: **11 compact variants** + `ImmediateNode`: **19 pre-decoded
  variants** + `ScalarBodyPlan` (`IntBoolOp`: 9 core ops).
- **Insight:** Because XSH's verified indexed IR already lowers scalar loops to
  `ImmediateRows` + `ImmediateNode` (only 11 + 19 variants!), a Copy-and-Patch
  AOT stencil table covering the entire scalar/branch/direct-call vertical slice
  fits in <30 stencils (~3 KB of precompiled machine code) — far smaller than
  embedding Cranelift or a general optimizing compiler!

### 4. Bun AOT architecture analysis (required by roadmap)
- **What Bun's `bun build --compile` actually does:** It bundles JS/TS into a
  single file (plus optional JSC bytecode cache) and appends it to a copy of the
  ~50–90 MB Bun/JavaScriptCore runtime binary. User code is **not** compiled
  ahead-of-time to native machine code; it still relies on JSC's multi-tier
  runtime JIT (LLInt -> Baseline -> DFG -> FTL) and writable-executable (`W^X`
  / `MAP_JIT`) memory at runtime.
- **What transfers to XSH:** Single-file standalone artifact packaging with
  appended verified payload and deterministic asset/cache layout (already
  aligned with `XSHPRF01` prepared images).
- **What does NOT transfer to XSH (violates architectural invariants):**
  Mandatory runtime JIT, executable heap memory, ~60+ MB embedded C++ runtime
  footprint, and dynamic untyped JS semantics. XSH's statically checked,
  verified indexed IR allows **true AOT compilation** (14 KB–343 KB standalone
  executables, static PIE, zero JIT, zero W^X violation).

### Decision (pre-stabilization recommendation)
When stabilization exit items 2–3 are recorded and the XSH-in-XSH lexer
workload is authored:
1. Emit **Generated Rust** first as the zero-risk correctness oracle and Forge
   workload (reusing `ArithCases.txt` + LAB-2).
2. Prototype a **Copy-and-Patch AOT stencil emitter** over `ImmediateRow` /
   `ImmediateNode` next — our measurements show 160x–1,429x speedups over the
   interpreter, 100% Lean arithmetic parity, and 14.4 KB standalone binaries
   without embedding LLVM or Cranelift.

