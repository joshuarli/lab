# LAB-35: Can a dominating checked guard specialize a hot record argument call?
Status: completed
Priority: P0
Effort: S

## Summary
Study the one existing XTS `expression` positive `yield_follows(s)`
call. Can the callee's first false-return predicate be tested directly
on the caller's already-bound checked Cursor before constructing the
full call, without changing argument evaluation, retained snapshots,
ordering, errors or checkpoints? Receiving owner: XSH compiler
effect/representation optimizer. This is a source-only narrow legality
screen, not an XTS product optimization or a compiler prototype.

## Motivation
At actual XTS da724127, the complete previous seven-source Tinyspy
transpile attribution profile has two separate yield_follows call sites.
The positive site is 332 calls, 911,768 attributed allocation bytes,
1,537,186 exclusive/inclusive ns; the parent transpile is 96,114,989
allocation bytes and 793,692,644 inclusive ns. This is 0.95% and 0.19%
of that one measured parent attribution, not possible savings or
branch-false counts. The negative call in the preceding branch is separate
(245 calls); leave it alone. The current helper has an immediate false
return on checked kind and text before context read or scanner.peek.
Existing argument is the same lexical `s`, not an evaluated expression.
LAB19 motion, LAB23 ownership, LAB30 operator-text reuse, LAB31 record
evaluation and LAB34 generic preparation remain separate.

## Design
- Hypothesis: a false-path specialization of this exact total field guard
  can avoid full record argument materialization when the first callee
  action would return false. Preserve evaluation of the argument and its
  original order and version; for every true condition call unchanged
  helper with same record snapshot. No earlier branch or minimum guard
  moves. Unknown dynamic/owning arguments and any later arguments with
  observable behavior fail closed. A source analogy does not prove
  native or interpreter checkpoint equivalence.
- Inputs: exact current XTS da7241273b4f8fc5f8f86f0f6dad70dd20646851,
  parser source digest 7ccf24f70feaee5a87478e6767d8e55df1762d0c6da5fe343064919cbf7156bd;
  profiled published XSH b29303014216eda9e3ec3625f37d1b89d9003c34 and exact
  control release/pins in [registration](../../lab/evidence/refresh/2026-12-27-lab35-guard-call.md).
- Actual one-site local source arm with explicit caller guard and unchanged
  callee. Freeze direct XTS parser/emit fixture and independent source
  controls; run check and compare projected actual outputs/diagnostics on
  isolated original and candidate copies (no product writes, no timing).
  Negative controls distinguish duplicate/effectful argument evaluation,
  eager argument checked failure, native fatal checked arithmetic,
  snapshot/version roots and earlier-branch short-circuit.
- Budget: two small independent source fixtures, existing exact binaries,
  no core build/native codegen, no model/sealed task, coordinate shared
  CPU and do not compete with LAB30 timing. No new comprehensive compiler
  pass, actual allocation or coverage claim.
- Decision: refine only if exact source guard is total within its checked
  concrete Cursor type, all direct observable source controls match, and
  invalid generalized motion is rejected by the proposed local contract.
  Require actual matching native/checked IR admission, profile/observer,
  error and cancellation equivalence and real workload benefit before
  product implementation. If small measured site ceiling already makes
  standalone implementation unwise, retain legality only and defer.

## Decision
**Refine the entry admission constraint; defer standalone implementation.** [Actual result](../../lab/evidence/refresh/2026-12-27-lab35-guard-call.md#actual-result--2026-12-27-utc): actual exact XTS one-line source alternative passed both b293 checker arms and 14 projected parser/emit outputs byte-identically across four runs. Independent current 4201 controls passed 22/22, including retained snapshots, fault span and later-argument effect/checked-error/cleanup negatives. Old callsite attribution is <1% parent allocation and <0.2% parent inclusive time; no false-guard count or speedup. Preserve existing argument evaluation and version, observer/poll and failure/ownership semantics. Reopen only broader verifier-backed entry specialization with material actual product economics; no compiler build or production change.
