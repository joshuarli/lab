# LAB-3: Which native backend gives the XSH lexer an end-to-end slice with the smallest trusted machinery?
Status: accepted (source study allowed now; native implementation gated on stabilization)
Priority: P1 (assumed)
Effort: L

## Summary
On the XSH lexer written in XSH, compare generated Rust (oracle), Cranelift, and
a deliberately small stencil backend (Copy-and-Patch) over verified indexed IR.
Decide which backend, if any, the roadmap's native vertical slice should build
first, and whether copy-and-patch makes immediate execution plus efficient
native code possible without a heavyweight optimizer. Receiving owner: XSH
native-compilation campaign. Does not replace the Rust lexer.

## Motivation
- Roadmap (`docs/roadmap.md`, "Campaign: native compilation"): approved
  2026-12-17; starts at the qualified revision with a baseline measurement and
  one small program; milestones: typed SSA, scalar computation, direct calls,
  one host operation, checked failure with cleanup, an executable; requires the
  Bun AOT architecture analysis.
- Copy-and-Patch (Xu and Kjolstad, OOPSLA 2021): stencils are compiled ahead of
  time by a C compiler into machine code with holes; the runtime copies and
  patches relocations. The paper reports fast generation and code competitive
  with baseline compilers, and its stencils are produced by LLVM at build time.
  That build-time dependency and stencil-set size for XSH's operations are the
  open costs here. Details to be re-read from the primary source in step 1;
  none of the paper's numbers are assumed to transfer.
- Deegen (Xu and Kjolstad, arXiv 2411.11469): one bytecode semantic definition
  generates interpreter and JIT. Relevant insight: a single semantic source
  prevents interpreter/backend drift. XSH's analogue is the indexed IR plus its
  Lean definitions; the experiment asks whether per-row stencils can be derived
  from one definition. A mandatory JIT, C++ or LLVM runtime dependency is out.
- Forge already reports XSH at 1.21x LLVM instruction count; Forge qualification
  is a separate campaign and generated Rust may serve as a Forge workload.

## Design
- **Hypothesis and disproof.** A stencil backend covering the lexer's IR row set
  is materially smaller than a Cranelift backend and reaches at least a
  registered fraction of generated-Rust throughput, with lower compile latency.
  Falsified if the stencil set or relocation machinery exceeds the Cranelift
  integration in maintained lines and still trails it, or if it cannot express
  checked failure with cleanup without a second semantics.
- **Scope and non-goals.** Source bytes from a file, loops, branches, direct
  calls, checked failure, observable cleanup, token output, standalone
  executable. No optimizer, object linker, register allocator or assembler built
  beyond what the slice needs. Not production integration. No mandatory JIT or
  executable-memory requirement in the shipping path (an ahead-of-time emitted
  artifact is the only form recommended).
- **Gate.** Native implementation work starts only after the roadmap's
  stabilization exit is verified (see
  `evidence/refresh/2026-12-24-singularity-grounding.md`). Until then: IR row
  census of the lexer, profiling, Bun AOT analysis, design comparison and
  isolated non-production probes only.
- **Inputs.** The lexer workload as pinned in the registration page, the Rust
  lexer and Lean lexer corpus as independent references, pinned toolchains and
  CPU. Resolve before running: exact lexer file revision and corpus digest.
- **Method.** (1) IR census and Bun AOT analysis. (2) Generated-Rust backend
  from the verified IR: correctness oracle and throughput ceiling. (3) Cranelift
  slice. (4) Stencil slice. Compare compile latency, code quality, startup,
  throughput, binary footprint, dependency burden, portability, hardening
  (static PIE, W^X), semantic integration and validation complexity. Each
  backend goes through the LAB-2 harness; outputs must match the Rust and Lean
  lexers token for token and error for error.
- **Controls.** Positive: interpreter outputs. Negative: LAB-2 mutations in
  lowering (drop a cleanup, skip an overflow check); corrupted IR must be
  rejected by the verifier before emission.
- **Budget.** CPU only; one backend lane at a time for timing; quiet windows for
  authoritative numbers.
- **Decision rule.** Preregistered per axis in the registration page before the
  first measurement. A recommendation to adopt is not authorization to merge.

## Alternatives considered
Starting from Cranelift without an oracle (no independent reference); LLVM
(rejected by constraints); a mandatory JIT (rejected by constraints).

## Open questions
Stabilization status unverified for steps 2 and 3 of the exit. **Blocker:** no
lexer written in XSH exists at the pinned revisions and no Bun AOT analysis
document exists (grounding page, inventory). The native campaign owner authors
the lexer; this task consumes it. Until then only the census and the Bun
analysis proceed. Measurement runs use usr's `tools/experiment`.

## Decision
Pending.
