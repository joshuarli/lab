# LAB-44: Which scalar call route actually refuses fieldless tag transitions?
Status: completed
Priority: P0
Effort: M

## Summary
Close the actual observed call-route attribution behind LAB39. Determine
whether a typed nominal fieldless enum alone or its early-return body
shape blocks the existing scalar call plan. Qualify actual Int/Bool
positive routes, matched finite tag transitions, exact source semantics
and refused cases. Receiving owner: XSH interpreter scalar-call plan,
independent of native-program lowering.

## Motivation
LAB39's ordinary source allocation slopes showed +422 B/call for the
fieldless tag transition, +2240 for mixed Cursor and +2648 for projected
guard, with different count slopes. That is not exclusive frame
attribution. Current scalar_calls.rs header eligibility refuses
LoweredType::Tag and its generic ExprKind is Int/Bool; separately
compile_body accepts only supported prefix statements and terminal
shapes, not arbitrary early-return branches. The real XTS meaning_rank
has both issues and its actual caller must eagerly evaluate
statement_meaning(...), even when the rank is already implied.
The existing profile scalar_plan_calls counts actual verified integer
plan entries, not all fast routes or frame allocations.

## Design
- Compare the same 25 finite tag transition pairs in exact original
  meaning_rank, terminal conditional tag equivalent, primitive integer
  early-return shape and primitive terminal conditional shape, plus
  simple Int and Bool positive routes. No production code edits.
- Actual route witness: published b293 (XTS profile pin) and 4201
  (current control release) xsht profile with exact per-call counts,
  complete/zero lost hooks, precise source spans, existing forced-frame
  negative. Add exact trace observable parity in current 4201 where
  exposed, without timing. No new core/instrumentation if existing
  route counters actually distinguish positive controls.
- Typed negatives: nominal identity of equal-named variants across
  modules, nonfieldless payload equality, wire enum identity/conversion,
  erased Any, default behavior, tag return vs tag argument separately,
  eager second argument effect and fatal obligation. Compare route
  refusal and actual error event/source locations; no tag/integer
  public coercion. Test source-only independent oracle and checker.
- Current exact master source and pinned input, frozen cases and
  stop/decision are recorded in
  [registration](../../lab/evidence/refresh/2026-12-27-lab44-scalar-tag-entry.md).
- A plan candidate needs two independently justified pieces: authenticated
  fieldless nominal tag layout/equality/argument-return materialization,
  and a shape-supported control-flow plan. Do not conflate nested
  terminal equivalent with original early-return donor admission.
  Preserve argument order/once/defaults, nominal type and payload/wire
  domain, observer/cancellation and exact failure spans. Fail closed.
- No native-program lane overlap, production patch/commit, new compiler,
  model/sealed task or timing claim. If existing route witness is
  inadequate, document minimal read-only opt-in observer patch and
  larger-host gates; if adequate, use it without duplicating machinery.
  Reopen implementation only with both exact supported shape and
  product-economics/observer/interrupt qualification.

## Decision
**Defer standalone fieldless-tag scalar plan.** [Actual result](../../lab/evidence/refresh/2026-12-27-lab44-scalar-tag-entry.md#actual-result--2026-12-27-utc): eight complete observed route runs all preserve source/output/call counts, simple Int 25/25 scalar in ordinary and 0 forced, supplied Int default1/1 versus omitted0/1. Both preregistered computed-Bool and current nested integer-rank positives actually had zero scalar entries; all tag cases zero. Two 4201 trace pairs exactly preserve ordered identities, including eager tracked argument and fatal second argument before callee. The existing counter works, so no new investigator patch. Actual Tag header/representation, early-return/control budget and direct caller-shape gates are separate; no claim of exact nested refusal reason without row evidence. Preserve native/ordinary owner boundary, nominal identity, value/evaluation and observer/interrupt semantics; reopen only actual prepared-row admission proof, exact real XTS route/economics and independent qualification. No compiler or product changes.
