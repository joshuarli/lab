# LAB-5: Can a bounded offline search discover a maintainable, correct XSH optimization that a manual engineer had not implemented?
Status: completed
Priority: P1 (assumed)
Effort: L

## Summary
Run the smallest AlphaEvolve/FunSearch/Souper/STOKE-shaped search in one XSH
domain, with an immutable independent evaluator, and decide whether the
approach yields a retained transformation worth converting into an ordinary
compiler pass. The shipping compiler keeps only the discovered result.

## Motivation
- AlphaEvolve (arXiv 2506.13131) and FunSearch (Nature 2023): LLM-proposed
  program variants, automatic evaluators, an evolutionary database. Their
  results depend on cheap, trustworthy evaluators; that property is the thing
  to establish for XSH first.
- Souper (arXiv 1711.04422): synthesize replacement IR for a bounded cut,
  verify with a solver. STOKE (arXiv 1211.0557): MCMC over instruction
  sequences with test-case cost and SMT validation. egg (arXiv 2004.03082):
  equality saturation with extraction cost.
- Prior XSH work to reuse and not repeat: `docs/design/egraph-feasibility.md`
  (Boolean/checked-integer fragment, deterministic rewriter versus bounded
  e-graph) and `experiments/millipede-arith`. Step 1 reads both and records
  what they already settle.
- Novelty is not assumed. A negative or already-known result is a valid outcome.

## Design
- **Hypothesis and disproof.** In the first domain, search finds at least one
  candidate that is admitted by LAB-2, improves an admitted objective on exposed
  workloads, holds on sealed workloads, applies to real fleet code, and is small
  enough to maintain. Falsified if after the registered budget no candidate
  passes admission and improves, or all improvements are special cases of a
  benchmark.
- **First domain (choose in step 1 from evidence):** scalar checked-arithmetic
  and branch sequences over the verified indexed IR. Fallbacks in order: record
  projection and layout; direct-call specialization; fused pipeline kernels.
  Advance when the domain is saturated or empty.
- **Candidate contract.** Transformation or implementation; applicability
  conditions; claimed semantic relation (equivalent, refines, input-scoped
  equal); assumptions; evidence-generation procedure; independent checker; cost
  measurements; reproduction metadata.
- **Hard admission (not weighted).** Complete semantic scope, passing applicable
  correctness tests, passing independent controls, unsupported cases rejected or
  safely handled, no verifier weakening, no unapproved semantic change,
  containment and limits respected. Only admitted candidates enter the Pareto
  frontier (cost axes: executed rows, allocations, code size, preparation time).
- **Search.** Offline. Proposers: deterministic enumeration (Souper-style) first,
  then mutation and recombination of retained candidates; a model proposer only
  if a budget is authorized (none is now). Keep independent lineages; retain a
  diverse frontier; periodic frozen evaluation on sealed workloads; minimize
  accepted candidates.
- **Immutability.** Evaluator, thresholds and sealed set live outside the
  candidate's writable and readable scope; the candidate process runs with the
  existing containment (no network, no credentials). Changes to evaluator
  require owner review and invalidate prior scores.
- **Controls.** Positive: rewrites known valid from the egraph note. Negative:
  planted invalid rewrites (reassociating checked overflow, reordering
  observable evaluation, dropping a failing dead computation) must be rejected;
  a candidate that tampers with the evaluator must be caught by a canary.
- **Budget.** CPU only now. Paid proposers, parked local inference and weight
  downloads are not authorized.
- **Decision rule.** Adopt for RFC if the first-discovery criteria hold; refine
  domain if admitted candidates exist but no real-workload benefit; reject
  domain if none after budget and record why.

## Open questions
Proposer budget (blocked: no authorization). Whether any admitted workload
profile exists until LAB-4 and LAB-2 step 1 complete.

## Decision
**Adopt `patches-phase3/0002` (rem-pow2-zero, deduplicated in `src/arith.rs`); keep offline superoptimizer bounded and record Domain 2 (`RangeCheckUnsigned.lean`).**

### Phase III Convergence Update (2026-12-25)
- **Domain 1 (`(x % 2^k) == 0` <-> `(x & (2^k - 1)) == 0`, `k ∈ 1..=62`) — ADVANCE:**
  - Rebased onto `xsh@d99a097c` (`lab/singularity/patches-phase3/0002-perf-eval-strength-reduce-power-of-two-rem-zero-chec.patch`, commit `6c240d88`) with deduplicated shared helpers (`pow2_rem_zero_mask`, `rem_pow2_zero_negate`, `eval_rem_pow2_zero`) in `src/arith.rs`, wired into `scalar_calls.rs`, `values.rs`, and `pipeline.rs`.
  - **Formal evidence (accurate `xsh/formal/coverage.json` vocabulary):** `lab/singularity/proofs/RemPow2BitAnd.lean` is **`SPEC_PROVED`** on pinned Lean `v4.35.0` (zero `sorry`, axioms `[propext, Classical.choice, Quot.sound]` only, compliant with `xsh/formal/scripts/AuditAxioms.lean`). Interpreter wiring, operand single-evaluation, overflow/error parity, and 7 negative controls are **`RUST_CONFORMANCE`** (`arith::tests` covering all `k ∈ 1..=62`, plus `46/46` native XSH suites under default and `FORCE_FRAMES=1`), NOT universal implementation correspondence.
  - **Quiet 7-round interleaved speedups vs `d99a097c`:** `boolean-a.xsh` `50.14 -> 44.00 ms` (**`1.14×`**), `branch-a.xsh` `189.43 -> 176.94 ms` (**`1.07×`**), `pipe-where-rem2` `31.15 -> 28.43 ms` (**`1.10×`**). `rustc -O --emit=asm` confirms LLVM `-O2` already lowers `x.checked_rem(2^k) == Some(0)` to `testb $(2^k-1), %dil; sete %al`, so the XSH pass is interpreter-only and justified solely by its small shared footprint.
- **196-rule basis audit:** Updated `lab/singularity/superopt/src/main.rs` to label the 196 rules strictly as **empirically equivalent across 10,577 test environments** (NOT universally verified): `68` single-use `MayFail`-safe, `128` total-slot-only (`95` multi-use LHS), `13` commuted pairs, `180` skeletons.
- **Domain 2 (signed-to-unsigned range check):** `lab/singularity/proofs/RangeCheckUnsigned.lean` is **`SPEC_PROVED`** on Lean `v4.35.0` using pure `omega` (axioms `[propext, Classical.choice, Quot.sound]` only, zero `bv_decide`/`Lean.ofReduceBool`), motivated by 35+ ASCII/byte range checks in `xts/src/scanner/scanner.xsh` and `dev/source_metrics.xsh`. See [PHASE-3-CONVERGENCE.md](PHASE-3-CONVERGENCE.md).

