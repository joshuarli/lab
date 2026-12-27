# LAB-31: Separate record storage liveness from operand evaluation effects
Status: completed
Priority: P0
Effort: M

## Summary
Can a future compact record compiler eliminate dead physical field stores
without illegally eliminating, sorting or moving the operand evaluations
that produce them? Study one concrete legality distinction: final record
field ownership/order is not execution liveness/order. Receiving owner:
XSH compiler effect algebra and native representation implementation.

## Motivation
LAB-19 addresses invariant read motion and dominated computation reuse;
LAB-23 consuming forwarders preserve retained snapshots; LAB-25 distinguishes
resource release from lexical cleanup. LAB-7 and LAB-5 establish strict
evaluation and checked errors as barriers. Neither a pure capability mask
nor proof of the last writer proves evaluation erasability.

The current scalar RecordReturn implementation explicitly evaluates field
operations in source order into SmallVec and then materializes sorted
storage; the full typed checker separately derives last field writers.
The latter proof must not be reused as a proof that earlier operands can
be erased. The actual XTS scanner constructs Cursor with Context and
mixed field types, and XLD constructs relocation rows and all-Int Step
records using checked operand expressions. Layout work is load-bearing at
these boundaries, but current hot functions may not satisfy the scalar
return optimization admission. Do not claim they do.

## Design
- Hypothesis: separating an ordered evaluation schedule from final slot
  mapping admits direct canonical scalar placement with identical
  expression order/checkpoints and a narrower discard rule for provably
  total, effect-free, non-owning scalar operands. A later writer kills
  storage liveness, not evaluation or resource obligations.
- Test source-level analogues of canonical named-field placement,
  reordering, overwritten operand elision and preserving original
  evaluation before final materialization. Counterexamples must include
  competing fatal faults, checked propagation, mutation/ordered effects,
  resource scopes/defer, and committed/partial update behavior.
- Inputs: current XSH master 3aa4dcb9692136f1fd0b3797653a0c4a6fd69639;
  published static Crabc x86 runtime 4201fdd5ccafb958839a81aa25558a671ed31d9c,
  xsh SHA 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
  xsht SHA 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
  XTS296bb3346211fa91a6b28aeca644ea636430ac5c and
  XLD3c24a3806746e683fd7143967e9364ff6dd4b2e8 pinned real source examples.
- Scope: private, source-only fixture/control run against published
  ordinary and forced-frame evaluator. No compiler implementation,
  generic effect syntax, alternative ABI/layout, observer/poll rewriting,
  actual author/fleet program execution, broad corpus or model call.
- [Registration](../../lab/evidence/refresh/2026-12-27-lab31-record-evaluation-effects.md)
  freezes actual cases, oracles, safety contract and bounded execution.
- Must hold: source order, exactly once, final typed record equality,
  checked/fatal first failure and original operation span identity
  (source analogues can only identify the operation, not preserve exact
  compiler locations), original mutation/cleanup/ownership and all
  existing cancellation/observer checkpoints. Unknown, effectful,
  potentially failing, allocating/owning or observer-bearing operand
  evaluations are not erasable merely because their result is dead.

## Alternatives considered
Sort operand evaluation to match canonical storage: unsound unless a
verified full commutation proof. Drop an overwritten operand based only on
checked field-writer map or empty public effects: unsound in general.
Evaluate once in lexical order, privately place the scalar into final
known index, publish only on success: bounded candidate, current
implementation already resembles it. Do not expand beyond this if current
code already achieves the necessary separation and no measured opportunity.

## Open questions
Whether direct final scalar slots would improve any measured real runtime
after SmallVec inline path; exact verifier and observations preserve the
necessary contract; source fixture tests cannot prove allocation or
runtime compiler correspondence.

## Decision
**Refine the local ordered-evaluation/final-storage contract; reject naive reorder, overwritten-operand elision, and partial publication.** [Actual result](../../lab/evidence/refresh/2026-12-27-lab31-record-evaluation-effects.md#actual-result--2026-12-27-utc): 68/68 independently checked source-control invocations, 34/34 exact cross-mode parity (forced frames requested, no native route marker), 22 intended negative divergences. Current ScalarRecordReturn already evaluates in source order before sorted storage; no new native admission or measured remaining cost is established. Defer direct private scalar placement implementation until actual hot-row cost and verifier/observation/interrupt/ownership qualification justify it. No compiler build, production change or performance claim.
