# LAB-112 preregistration: exact P2 source experiment, not product candidate qualification

[LAB-105](../../../docs/research/LAB-105-nominal-error-patterns.md)
established real P2 source burden and current runtime equivalence for the
**existing** nested/direct-statement routes, not an implemented candidate.
This lane writes a detached source patch inside Lab only. No XSH checkout
mutation or push, source/consumer execution, core build, model call, sealed
corpus or production change. Acceptance here is source applicability,
reproducibility and precise handoff, not compiled behavior.

## Pins

XSH observed master 35e375a971999a07faafd7267932d69277ee4d91,
retained source exact matching Git blobs (independently compare connector
and retained preimages):

- src/sema/check/pattern.rs 1c46c7321f1f55831b9022f3c331d468e881162a
- src/sema/check/stmt.rs 3607c904deaf70884ef94c1ef72cbe6f85c6f866
- src/sema/check/expr.rs 54fc327a42ad65ff42a94da5981f0b354f9bb087
- src/sema/check/decl.rs c42099e6450b2b14cfa845b6c2ec831fd5ce86b8
- docs/SPEC.md 87451d5087f31484f99752149397312b863c1f1e
- docs/agent-context.md d1cfffbb73e1e5343802a0fd806732868613efc8

XSQLite observed main 79433cc77e9df24cadca54796583e7631be46849,
three preselected real value-tail rewrites from LAB105:
src/cli/main.xsh a693f3660df68b5e01952d4536b7f06a4499a130:297–299;
src/api/engine.xsh 09bf84e25a289a832688910b4e8e57627dc5dd40:1890–1892;
src/api/file.xsh 9d17faddf69961c74f76952e458ae308c794bf10:1301–1303.
Exactly remove Err binder and single inner variant match, preserve
the exact outer branch body and all original typed payload names.
No product/source consumer test here.

## Source hypothesis and boundary

Keep old proof and all existing accepted forms. New sufficient
coverage only in value-position match (expr and value-producing tail,
not no-value ProcCompletion) when the original checked subject already
is concrete Result[_, F] and F is one visible, nonempty canonical
ErrorFamily. Refuse inference/recovery, broad Error, Any, validated
wrapper, ProcessError carrier, variant singleton or Union. No widening,
constraint, type resolution or runtime change. Use existing checked
canonical family map and resolved variant metadata. Do not count
a foreign or invalid pattern or arm with guard; if diagnostics show an
error in the check of that match, keep existing proof/error behavior.
Use existing Result Ok or whole-Err proof, count only exact Err
constructor payloads. Unfold checked transparent group, alias and
alternative; accept variant coverage only with canonical family,
known variant, distinct known fields and total binding/wildcard
payloads. Conservatively refuse record/tuple/literal/refining patterns
even when some other solver could prove total. Count checked
whole-family tests and facets only via existing exact family and
static guaranteed facet declaration. Unresolved/shadowed patterns never
establish new completeness. Avoid changing any existing proof API;
call the same local helper on both value paths, preserve old
`patterns_are_exhaustive_arena` for statements, if-let/guards,
return inference and plain subjects. Reuse existing match spans and
checked flow publication only where value completeness established.
New failure names canonical missing family variants, independently
missing Ok, only when specialized proof applies; otherwise retain
existing fallback diagnostics. Mark no proof even on empty known family.

Reject patch if it needs P4, generic matcher rewrite, AST/runtime
reordering, error widening or broad control-flow changes. If exact
current verifier consumes a changed fact, record actual independent
Full gate and hold; do not guess trust. Existing spec §6.8 already
requires value exhaustiveness and excludes Result statement coverage;
do not grow normative prose. Guide correction independent of experiment:
typed Err binders preserve the declared failure type; current broad
Error still needs residual. Experimental guide separate delta only
after P2 qualifies; no product docs edited.

## Frozen larger-host acceptance (not run here)

1. Apply only source patch to exact pinned branch, independently review
   canonical/checker/API assumptions and build with pinned XSH
   verification toolchain via repo `cargo dev build`; run scoped
   `cargo dev gate` and ordinary full Linux qualification per exact
   repo AGENTS/TESTING. No weakening Full verification or static musl/
   Crabc shipping. Directly test both expression and tail value route,
   and unchanged statement/proc route. All baseline cases from LAB105
   corrected fixtures (copy byte-identical before execution) are expected
   unchanged except p2-complete, p2-facet, p2-alias and p2-record-wild
   become check success. p2-residual/nested, p4-nested, statement-p2,
   runtime remain accepted; every negative must remain rejected, with
   original type/field diagnostics at exact use spans; changed
   exhaustiveness diagnostic should distinguish missing closed variants
   and missing Ok, guard/literal/record partial not falsely exhaustive.
   P4 complete/partial/foreign/inferred/duplicate/statement and open Error
   remain rejected. Existing golden runtime unchanged.
2. New owned synthetic fixtures separately frozen with explicit expected
   baseline/candidate statuses, exact output and diagnostic codes;
   exercise actual candidate direct value execution in normal and
   forced frames, exact match subject eval once, first matching guard/
   branch, typed payload captures/aliases, same-family alias and
   same-named unrelated family, alternative coverage, missing new
   variant, duplicate fields, open/unknown/statement policy. No
   invocation of rejected programs. Compare actual runtime against
   independent golden and existing nested equivalent. Reject any
   deviation. Ordinary Full verifier, cache off/cold/warm, correct
   exact spans and unchanged broader errors; optional prepared-native
   if production owner has qualified runner, no native claim.
3. Apply exact three XSQLite source-only patch hunks to clean separate
   pinned source, no test execution here; only after real candidate
   checker build run baseline originals and candidate rewrites using
   the same pinned Buildlib project environment and exact module
   graph. At minimum original accepted/candidate accepted with genuine
   types and no extra diagnostics; baseline rewrites reject coverage
   before patch and candidate faithfully runs the corresponding existing
   SQL/state/failure tests on disposable synthetic DBs under the normal
   owner gate. Reject any changed result, error, state, cleanup or
   broadened typing; do not promote consumer pin.
4. Independent guide correction and conditional experimental guide
   patch have distinct pre/post hashes. Future authorized Luna evaluation
   requires frozen new exposed cases with typed closed family handling
   plus broad Error/guard/foreign/Union negatives, same model/harness,
   matched checker/docs, independent judge and no sealed material,
   failure-family/first-program cause classification, attempt/cost
   accounting. Do not run now, no fluency gain asserted. Compare actual
   editor burden and first-pass correctness; no widening merely to
   raise pass rate.

## Results
Pending.
