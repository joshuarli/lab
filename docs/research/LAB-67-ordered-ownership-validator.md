# LAB67: Can ordered effect/ownership validation admit eager fusion and FBIP?
Status: in progress
Priority: P0
Effort: M

Build a restricted executable translation-validator prototype grounded in actual
XTS donor shapes and current XSH semantics. Extend LAB19's local motion and LAB31's
record operand order into fusion and storage reuse; do not repeat LAB16 economics,
LAB53 range proof, or LAB60 slot allocation. A successful rule must preserve
first checked failure, cancellation checkpoints, delayed cleanup, observable
writes/reads and ownership lifetime. An unordered public capability mask is
not a legality proof. No production compiler/consumer changes, core build,
timing or inference.

- Closed symbolic schedule algebra: ordered effects and structured loop
  barriers, exact source/callback/view/typed proof premises, private
  nonescaping nonfailing sink recurrence, unique last-use record storage.
  Validator compares symbolic over unbounded iteration, independent
  finite operational simulator challenges legal and intentionally unsafe
  plans. Model premises are not authenticated XSH proof evidence.
- Actual reference donor: XTS duplicate_members eager temporary sink (LAB16
  parked as performance priority), plus distinct parse_as collect→outer
  append→remember_values as a real negative for interleaving/alias reuse.
- Actual published XSH checks and normal/force-marker controls: eager
  materialization versus preserving every predicate, deliberately naive
  prefix, staged vs mixed effects, retained/deferred record snapshots and
  real FsRoot ownership cleanup. Signal own readiness-witness child, verify
  cancellation/defer vs skipped late step. Exact pinned XTS three real
  parser form controls are unchanged source, not native/candidate proof.
- Reject any admitted divergent model or inability to distinguish planted
  counterexamples. Fail closed on unverified facts, observer semantics,
  identities, aliasing, possible allocation failure, first-error ordering,
  scope/poll changes. Future integration only exact verifier-authenticated
  facts and real matched product benefit.

See [registration](../../lab/evidence/refresh/2026-12-27-lab67-ordered-ownership-validator.md).
