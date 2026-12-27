# LAB-49: Does binding a computed Bool admit the actual scalar call route?
Status: completed
Priority: P1
Effort: S

## Summary
Resolve LAB44's computed-Bool caller failure using independent matched
source controls, actual profile route provenance and ordinary allocation
slopes. Compare `flip(i < j)` versus a single immutable prebound Bool,
simple literal/parameter control, omitted/default/optional cases and
eager failure/effect order. Study source mechanics only, no compiler
change.

## Motivation
On LAB44 both published releases admitted the simple Int call but not
`step_bool(i < j)`; ScalarCall::prepare accepts direct Bool literal or
slot, not arbitrary computed expression. The exact complete current
XTS Tinyspy profile source/definition span screen finds zero observed
strict primitive Bool-param / Int-or-Bool-return sites. Ten observed
simple Bool-param + Int/Bool return sites (943 calls) all have other
complex parameters and slot/literal/omitted Bool arguments. No actual
computed Bool candidate in that bounded observed pool. Even a positive
synthetic control does not justify a standalone product change.

## Design
- Hypothesis: prebinding a computed Bool once into an immutable local
  lets the same pure callee use an existing scalar route, with measured
  ordinary allocation request difference on the controlled loop.
  Reject if prebinding doesn't actually take the route, creates
  uncontrolled effects, or no actual material consumer candidate exists.
  Product case already weak on frozen XTS, so measure mechanics only.
- Exact current source XSH 75b973873fea4edfd4eb70dc80312e488b6de7d9,
  published current prior release 4201 and XTS b293 complete prior
  profile source pin declared in
  [registration](../../lab/evidence/refresh/2026-12-27-lab49-bool-call.md).
- Independently authored exact computed and prebound callsites with
  identical dynamic input, direct slot and literal controls, defaults
  and optional excluded shape, actual profile scalar route witness
  ordinary/forced, same ordinary runtime allocation counters at two
  bounded sizes and duplicate stability controls. Compare actual stdout,
  status, diagnostic and observer scope, plus later argument effect and
  fault controls.
- Source classification: validated visible profile definition/call spans
  joined to same pinned XTS bytes; lexical simple header filtering is not
  complete typed program eligibility. No actual consumer modified or
  executed. No timing, core rebuild, production PR, native-program
  changes, model/sealed tasks, or proposed broad Bool expression lowering.
- Decision: refine only bounded binding mechanics if true route and
  exact semantics, reject standalone product change on zero measured
  consumer occurrence. If binding does not admit, reject further premise;
  preserve negative evidence and precise caller/shape reasons.

## Decision
**Refine source mechanics; reject standalone product change.** [Actual result](../../lab/evidence/refresh/2026-12-27-lab49-bool-call.md#actual-result--2026-12-27-utc): 18 complete actual profiles, computed Bool 0/100 scalar entries vs immutable prebound 100/100, both forced0. Eight trace runs agree within mode; eager source-order binding preserves effects, naive reorder/short-circuit diverges. Six ordinary alloc-counter runs show exact 88 requests/10693 B computed vs 79/7761 B bound at both sizes and repeats, zero per-call slopes for both. No actual computed primitive Bool site observed in frozen XTS profile narrow pool. Preserve one ordered source argument temporary principle but no compiler/product/timing claim. Reopen on material actual occurrence, exact observer/interrupt and typed entry parity, matched product benefit.
