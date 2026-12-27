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

## Source-only results and exact continuation

Prereg commit abf244cb4782503a8da096e2fa9a2bdbb3f6b101. Verified
template preimage in addition to generated guide
docs/templates/agent-context.md 5cfe2ac67d3f588acadcc248584da38b3a21225b
against current connector and retained source. The two guide patches
edit both exact template and generated counterpart; on actual owner
integration regenerate with existing docs machinery and check exact
diff, not manual generated-only edit.

Actual detached packet (SHA256):
- source.patch 611c1667934fdb213bd994b7f6f73e3007d86b659ae830f87d47d176c59e594e
- guide-correction.patch 83098306f722d2b00e0368fc61c470ea89737727234689366eeb600d54735479
- guide-experiment-after-correction.patch 6d36eeab8fb5e74884377af4368c02e280149c18b9c4348656d6a9cbcb2cb9d6
- xsqlite-three-callsites.patch cca0c7e621c06c18ae549f6ba83181c690618012fee9e797a422e6f96556cdfe

`source-identities.json` contains all inspected preimage SHA256/Git blobs
and exact output-file digests per stage. `prepare_patches.py` only
generates standalone diffs using exact anchored one-match preimages.
`verify_source_packet.py` actually copied those verified files into
private disposable *minimal* scratch checkouts; all four patch stages
passed git apply --check, exact actual apply, all postimage hashes and
reverse --check. Independently reproduced identical diff/identity bytes
from original source, verified the generic resolver/spec untouched,
expr.rs only check_match_expr_arena changed, stmt.rs only
check_tail_match_arena changed, and pattern.rs only its isolated helper
insertion. Actual three XSQLite transformed files each removed exactly
two physical lines; branch body and payload capture names unchanged.
No product branch, repository source, compiler or runtime edited/run.
Raw unified diffs need their blank context line marker (a single space);
Lab outer git diff --check flags two such literal patch lines. Strict
source git apply --whitespace=error validates actual added source lines;
keep exact diff bytes rather than strip mandatory patch context.

### Canonical identity and actual flow boundaries

During source review, current decl.rs import_user_module's type
registration was found to install both canonical and namespace alias
keys. An alias may collide with another declaring namespace identity.
A `Type::ErrorFamily` and checked pattern narrowing identity are
already canonical; resolving a second time could map them to another
family. The experimental eligibility guard rejects any checked
identity for which canonical_error_family(checked_family) differs,
instead of normalizing twice. Compare the selected checked family
Name directly, then the variant belongs to that exact family's
known declaration. Added a frozen same-real-family alternate alias
positive and an independent canonical alias-map-shadow negative
(`use alpha as a; use beta as alpha`). This is a conservative guard
against adding a new exhaustive fact under ambiguous metadata, not a
claim to fix an existing resolver issue. No P4 union admission.

The source adds a sufficient proof with explicit field existence,
uniqueness and conservative binding/wildcard/group/alias/alternative
irrefutability; checked variant selection, whole-family tests and
guaranteed facet declarations count, raw record/tuple/literal
refinement does not. Existing Ok proof is preserved. The candidate
does not apply on open/Union/ProcessError/unknown/inference/recovery,
shadowed constructors or any match that already produced a check
error. False positives cannot be accepted on the basis of a naked
variant spelling. Existing ordinary proof wins and no generic proof
API changes. The tail value route retains the old no-value completion
discriminator, lazy unguarded extraction and old ordinary recheck;
the new result affects only a genuinely value-required completeness
boundary. Existing expr checked flow publishes the proven match span
as usual. These facts influence lowered control/verification, so
independent actual Full producer/schema verification, actual emitted
body and exact cold/warm receipt are mandatory. No assertion that the
source-only patch compiles or the actual verifier accepts it.

The pattern patch has 171+ new helper lines rather than broad checker
rewrites; the only integration callsites are the two value routes.
No existing acceptance, statement match or generic type inference
function directly modified. Current documented ordinary statement
Result policy retained. Invalid branch diagnostics abort the extra
proof; diagnostics use the incumbent value-match code and exact subject
span, naming canonical missing family variants where the new proof
actually examined them. Do not treat canonical qualified name in a
diagnostic as an in-scope source alias.

### Frozen larger-host packet and exact commands

`fixtures/lab105/` contains 29 byte-identical prior corrected fixture
files; `fixtures/lab105-candidate-checks.json` fixes all 24 expected
status/code outcomes. Ten new owned prospective controls under
`fixtures/candidate/`: explicit and tail direct value route plus
subject/guard ordering golden, alternate alias, alias-map shadow,
outer alternation, inferred pattern with already known family,
checked whole-family selector, added missing variant, duplicate field,
dynamic open carrier, no-value proc partial. New fixtures are frozen
for future execution only; no claim of their baseline or candidate
check success on this host. An unexpected syntax/effect/export
failure is a blocker, not a reason to weaken the gate. Keep both
candidate and baseline raw diagnostics. The prospective script
`verify_candidate.py` is parse-checked Python but **unexecuted**,
requires four explicitly built, revision-bound baseline/candidate
xsh/xsht binaries and a new private receipts directory; do not
silently download or use a stale tool. It checks accepted/negative
programs with the actual checker, only executes hand-authored
accepted runtime fixtures, requires byte-exact stdout/stderr/status
normal and forced, and verifies cold miss/store then *actual* warm
hit, Full count>=1, proof count=0 with
XSH_PREPARED_CACHE_VERIFY=1 and fresh private per-route cache.
No Trust, timeout fallback, or weakened verifier.

Owner continuation from clean exact XSH and XSQLite separate scratch
worktrees (not main, no automatic ship):

```sh
git apply --check "$PACKET/patches/source.patch"
git apply "$PACKET/patches/source.patch"
cargo dev gate src/sema/check/pattern.rs src/sema/check/expr.rs src/sema/check/stmt.rs
cargo dev build
python3 "$PACKET/verify_candidate.py" \
  --baseline-xsh "$BASE_XSH" --baseline-xsht "$BASE_XSHT" \
  --candidate-xsh "$CAND_XSH" --candidate-xsht "$CAND_XSHT" \
  --receipts "$NEW_PRIVATE_RECEIPTS"
cargo dev gate --full
cargo dev test linux
```

Use pinned approved Buildlib/Forge/verification runner per current XSH
AGENTS and docs/TESTING; exact ordinary Test/Lint, strict Full verifier,
no generic weakening, release-product qualification under owner if
later promoted. Add a focused native XSH regression in the production
test pyramid after the actual first candidate passes; the detached
owned fixtures are the acceptance source, not a substitute for
ordinary tests or Rust compiler success.

For XSQLite, inspect existing exact .work/tools pins and the typed
source graph before using an already built verified candidate:
`make check XSHT="$BASE_XSHT" XSH="$BASE_XSH"` on original source;
then in isolated copy apply exact xsqlite-three-callsites.patch
(dry-run check first). Baseline rewritten checker must reject only
the intended coverage at the three cases; candidate
`make check XSHT="$CAND_XSHT" XSH="$CAND_XSH"`, existing pure/typed
oracle and owner qualifier per current project's Makefile/AGENTS.
No tools installation or consumer release/repin, no live data.
These gates are prescribed, not executed.

Current guide correction independent of language change: remove false
claim that Err(e) always binds broad Error; retain actual current
closed-family nested idiom. Experimental second patch conditions
residual on known closed family/proven exhaustive value match, keeps
guard/partial/open caveats; owner rechecks guide against actual
qualified checker. Future Luna gate as preregistered, no model calls
or agent-gain claims.

**Disposition:** source patch ready for isolated actual qualification,
not compiled or tested as XSH. Recommend owner advance focused P2
only once real candidate gates and full product requirements pass.
No P4/Rust rewrite, no broader language change, no product edits,
no compiler or consumer execution. All current truth remains LAB105's
actual shipped checker/runtime results.
