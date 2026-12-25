# LAB-5: Can a bounded offline search discover a maintainable, correct XSH optimization that a manual engineer had not implemented?
Status: accepted (depends on LAB-2 evaluator)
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
Pending.
