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

Updated 2026-12-25 UTC (Phase II adversarial audit & fleet synchronization).

### 0. Fleet synchronization (`stuff@2ce32337`, `xsh@375bafb2`, `docs/native-baseline@bee867b3`)
- **Stabilization is CLOSED on Linux** (`release-93f6b993` published for Linux amd64/arm64 and macOS; Buildlib, Stuff, and Laputa acceptance passed).
- **Existing native compilation lane owns the lexer vertical slice** (`docs/native-baseline` `bee867b3`):
  - **First program:** `lex` in `dev/source_metrics.xsh:L67-L229` (160 lines; `crates/xsh-fs` baseline: `10,004M` instructions, **94% XSH code**, 6% native library, `17×` theoretical ceiling).
  - **Owner stop criteria:** stop if native `lex` fails to run in **≤ 1/5 (20%)** of the interpreter's instructions, requires `unsafe` code, or requires a second implementation of strings, lists, or maps.
  - **Key fleet finding:** real workload bottlenecks are **calls and data (`Str`, `List.get`, `Map`, `Any` checks)**, not pure scalar arithmetic (`ScalarBodyPlan` ran only 2,207 of 9M calls in the fleet baseline).
- LAB-3 coordinates with this lane rather than building a competing backend.

### 1. Lean arithmetic conformance (independent oracle)
- Verified **720/720 vectors** from `formal/corpora/ArithCases.txt` (`add`, `sub`, `mul`, `div`, `rem`, including `i64::MIN / -1 -> Overflow`, `i64::MIN % -1 -> Overflow`, truncating division toward zero): **100% parity** across Lean == Generated Rust oracle == Precompiled C functions (`lab/singularity/backend_slice/stencils.c`).

### 2. Adversarial multi-size scaling & assembly audit (runtime-supplied `argv` inputs)
**Accurate scope label:** `stencils.c` compiles complete C functions via `gcc -O2`; it measures **upper-bound native code quality / ABI cost**, NOT a complete Copy-and-Patch emitter performing runtime code generation, relocation, and patching. In-process loop timings are separated from process startup and compilation.

- **Assembly inspection (`objdump -d` on `xsh-backend-slice`):** confirmed neither `rustc -O` nor `gcc -O2` constant-folded or algebraically collapsed the loops. `rust_kernel_branch_rem` compiles to a genuine 7-instruction checked inner loop (`test $0x1, %cl`, `jne`, `add`/`sub`, `jo`/`jno` overflow trap, `inc %rcx`, `cmp %rcx, %rdi`, `je`), and both LLVM and GCC independently strength-reduce `i % 2 == 0` to `test $0x1, %cl`.
- **Linear $O(n)$ scaling across 50× runtime-supplied `argv` range (median of 21 in-process runs, independently checked against closed-form oracles $n^2$ and $-\lfloor n/2 \rfloor$):**

| Runtime `n` | `inline-a` Rust (`rustc -O`) | `inline-a` Precompiled C (`gcc -O2`) | `branch-a` Rust (`rem` / `and`) | `branch-a` Precompiled C (`rem` / `and`) |
| ---: | ---: | ---: | ---: | ---: |
| `100,000` | `0.065 ms` (`0.65 ns/it`) | `0.106 ms` (`1.06 ns/it`) | `0.111 / 0.111 ms` (`1.11 ns/it`) | `0.062 / 0.062 ms` (`0.62 ns/it`) |
| `200,000` | `0.130 ms` (`0.65 ns/it`) | `0.215 ms` (`1.08 ns/it`) | `0.222 / 0.222 ms` (`1.11 ns/it`) | `0.124 / 0.126 ms` (`0.62 ns/it`) |
| `1,000,000` | `0.678 ms` (`0.68 ns/it`) | `1.134 ms` (`1.13 ns/it`) | `1.166 / 1.205 ms` (`1.17 ns/it`) | `0.650 / 0.693 ms` (`0.65 ns/it`) |
| `5,000,000` | `3.571 ms` (`0.71 ns/it`) | `5.799 ms` (`1.16 ns/it`) | `6.071 / 5.978 ms` (`1.21 ns/it`) | `3.400 / 3.259 ms` (`0.68 ns/it`) |

- **Comparison context vs XSH interpreter (`--profile verification`, `n=200,000`, `xsht runtime-stats` execution-exclusive):** XSH `inline-a` `34.76 ms` vs `0.130 ms` Rust (`267×` in-process loop ceiling); XSH `branch-a` `177.23 ms` (`branch-b` `45.38 ms`) vs `0.222 ms` Rust (`798×` / `204×`) and `0.124 ms` C (`1,429×` / `366×`). These are **pure-scalar loop ceilings**, NOT expected end-to-end speedups on data/call-heavy fleet workloads (which `bee867b3` bounds at `7.2×–17×`).
- **AOT compile/link & stripped standalone footprint (separate from loop time):**
  - Generated Rust (`rustc -O -C strip=symbols`): `271.1 ms` compile, `343,256 B` (`343 KB`) binary.
  - Precompiled C wrapper (`gcc -O2 -s` + `stencils.o`): `108.7 ms` link, `14,472 B` (`14.4 KB`) binary (`stencils.o` = `2,360 B`).

### 3. Indexed IR row census & Bun AOT analysis
- `Int` (8 tags) + `Bool` (12 tags) + `ImmediateRow` (11 variants) + `ImmediateNode` (19 variants) + `ScalarBodyPlan` (`IntBoolOp`: 9 core ops).
- **Bun AOT analysis:** `bun build --compile` bundles JS/TS + optional JSC bytecode onto a ~50–90 MB JavaScriptCore binary that still relies on runtime JIT and writable-executable (`W^X` / `MAP_JIT`) memory. Packaging transfers; runtime JIT, W^X, and embedded C++ runtime size violate XSH's invariants.

### Decision (Phase II convergence)
**Pending actual `dev/source_metrics.xsh::lex` vertical slice in coordination with the active native lane.** Do NOT advocate Copy-and-Patch prematurely over the lane's chosen backend: `bee867b3` proves cheap safe calls into XSH's existing `Str`/`List`/`Map`/`Record` runtime (with zero `unsafe` and zero duplicated containers) dominate over raw scalar arithmetic. Contribute LAB-2 validation tests, LAB-5/LAB-7/LAB-4 representation insights, and the `ArithCases.txt` oracle directly to the native lexer lane.


