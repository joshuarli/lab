# LAB-44 — actual scalar route and fieldless tag prerequisites

[Task](../../../docs/research/LAB-44-scalar-tag-entry.md), frozen Lab input
`fa3a5b64c4fbbd2c96edcef7f9046744fc9bc041`. No compiler build, production
changes, model/sealed tasks or timing. Existing native-program integration
lane has confirmed no overlap (only local lexical subset/MIR release).

## Source and route contracts before test

Current XSH master `75b973873fea4edfd4eb70dc80312e488b6de7d9`.
Exact source Git blobs verified against inspected checkout:
scalar_calls.rs bf72266eb97f06726d0c01a15774a39277f7f69e,
eval.rs 03166204ce054d00fe25ed527964c8d54e4ed24b,
profile.rs d1c8007c4a15e37c713d8709f2e2de28db9d6821,
explicit_run.rs f8593c9133949c471f964c4cf195a129b5ee6aa2,
value.rs feabb76e21ec5d5a6cc7b964c0cc0ac989205646,
xsht cli tests b275e3dfcc8640f405f8b8770420fafbc9f47399,
SPEC 87451d5087f31484f99752149397312b863c1f1e.
Published 4201 has identical scalar_calls.rs/profile.rs; b293 scalar plan
source differs (d80548b2b7cba59a12bcafbbe46b2190be852204) but profile.rs
same. The route witness counts actual observed verified integer
execution-plan entries, not every fast expression or frame allocation:
profile.rs:450 increments scalar_plan_calls only for CallRoute::ScalarPlan,
included in calls; existing cli tests assert observed routes and all
zero on forced frames. `xsht profile --json --quiet` keeps ordinary
scalar plans, and report completeness must be true with zero dropped,
zero omitted and target spans. No new observer patch if this exact witness
works; zero scalar_plan_calls alone does not show which alternate route
ran.

Actual XTS da7241273b4f8fc5f8f86f0f6dad70dd20646851,
project/exports.xsh meaning_rank (line18) and exported_meaning line641:
`found = meaning_rank(found, statement_meaning(project, file, stmt, name, depth))`.
LAB39 found +422.08 ordinary requested bytes/iteration, -2.8 requests
call minus inline; prior profile same site369 calls, 1.015MB, scalar count0.
Not an exclusive frame allocation proof. Current compile_body requires
supported prefix Let/LetInt/LetBool statements (line1620–1642) and
supported terminal body; actual donor multi-statement early returns are
therefore an independent shape gate in addition to nominal Tag.
ScalarParamLayout excludes Tag, header_eligible (line815–843) permits
Int/Bool/Str/Record/PureCallable checks but not Tag param/return, current
ExprKind Int/Bool only; prepare_ground and ScalarCall::prepare both
have admission gates. Actual LoweredType::Tag is coarse, not nominal
type or payload proof. LoweredTagValue includes type_name, variant name,
fields and optional wire; fieldless tags are shared through unit_tag_value
TLS cache (capacity64, keyed by owner, spelling and exact wire mapping).
Equality uses nominal owner + name + wire + semantic fields; cannot
replace by integer ordinal or Arc pointer identity. Existing declared
pattern variant table/checked schema authenticates owner and variant
fields, not automatic safe tag entry. Source observing plans decline
under coverage if branch/call events incomplete; do not weaken this
guard, exact argument schedule or cancellation cadence.

## Frozen runtime controls and oracle

[controls.xsh](../../../docs/research/patches-lab44/controls.xsh)
blob b9b46733f1a9b76e352751ec452bc794343881f6 and
[route_left.xsh](../../../docs/research/patches-lab44/route_left.xsh) /
[route_right.xsh](../../../docs/research/patches-lab44/route_right.xsh)
same source blob 4f279987590aa11f3bcf7fbbcb1d110e79184ed2, different modules
and actual nominal owners. Both published pairs, b29303014216eda9e3ec3625f37d1b89d9003c34
(xsh SHA4c98d578490d755316c8922bc7d582004b96dd26af490d204b3b36361b0b016f,
xsht SHA8083ce60ddf32bf51e7036a4b2a30a996f99e1eebede9d4e1d82bdfced582fa7)
and 4201fdd5ccafb958839a81aa25558a671ed31d9c
(xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9).
Use exact private cwd with module root pointing to it and prepared cache
off. No author or unrelated fleet code. One checker-directed mechanical
spelling correction may be registered before runtime if needed; never
alter semantic assertions. Stop on unrelated additional failure.

- Check controls with both exact xsht pairs. Independently authored 25
  transition pairs use max rank oracle, tag declaration order deliberately
  different from rank semantics. Primitive integer early/nested functions
  are independent numeric analogues, no public tag coercion. Plain
  Int/Bool positive controls; isolated Tag param / Tag return blockers.
  Explicit/default argument variants, alias equality, payload field equality,
  wire conversion and identity, equal-named cross-module tags via Any,
  explicit require rejection of wrong owner. Eager tracked arguments print
  first then second even with first .Unknown, when winner already implied.
- Run xsht profile --quiet --json <profile> controls.xsh -- success
  and -- fatal 0 in ordinary and force requested for both releases
  (eight reports). Success exact stdout three lines:
  first; second; 25 rank pairs; defaults; aliases; payload; wire; nominal; eager.
  status0 and empty stderr. Fatal status3, no stdout, division-by-zero
  at `let _ = 1 / zero` inside fail_tag (not at outer ranking call).
  Report fatal executed status3; require complete and no missing hooks.
- Profile pure calls in success:
  step_int25, step_bool25, int_rank_early25, int_rank_nested25,
  meaning_rank26 (incl tracked example), meaning_nested25, tag_bool25,
  tag_return25, int_default2, tag_default2, alias_eq2, payload_eq2,
  wire_eq2, nominal_eq2, dynamic_eq2, require_meaning2. tracked proc2.
  Actual exact source spans must map to target definitions and distinct
  callsites, no malformed row. Under forced marker all targeted scalar
  counts must be zero, including simple primitives. Ordinary simple
  step_int/step_bool25 scalar calls each for both releases; current
  4201 int_rank_nested expected25 positive, int_rank_early0;
  b293 nested shape observed but not assumed identical to 4201.
  All Tag/payload/wire/Any/enum-default cases zero scalar entry, exact
  semantics preserved. Int-default supplied/omitted routes separately
  observed (do not presume equal route). Fatal fail_tag1, meaning_rank0
  because arguments evaluated before invocation; no scalar claim.
- On 4201 also run trace --raw --trace-format jsonl --trace-file <events>
  controls.xsh -- success / fatal 0, both requested modes (four traces).
  Require status/stdout/stderr agreement with profile. Compare ordered
  event identity (event_id,parent_event_id,depth,kind,name,source span,
  definition span) across modes, not times; explicitly report deviations.
  This is an actual trace observer control, not proof of coverage or
  cancellation cadence in proposed Tag plan.
- Serial low priority, watchdog15s per small run, no benchmark timing,
  no new core or native plan. Repeat only on actual transient invocation
  infrastructure failure, not divergent semantics or route.
  Keep complete profile/trace report digests and normalized relevant
  callsite rows/counts, exact output/diagnostics and trace equivalence.

## Decision before run

If actual current Int/Bool positive witnesses and force0 negative hold,
we can distinguish scalar-plan admission from ordinary alternate route
without new instrumentation. If int_rank_nested admitted but int_rank_early
refused while both tag shapes refused, there are two separate prerequisites
for actual donor: typed nominal tag support and early-return control
shape, not merely bit layout. No standalone enum implementation unless
precise actual receiving source has significant eligible route cost.
Document a minimal future interpreter plan candidate only for closed
ordinary fieldless ground enum exact bindings, no wire/payload/Any/
generic/default omission/capture ambiguity, eager original argument
evaluation, same nominal owner and variant identity at entry and return
using existing semantics, TAG branch/constant/compare proof, observer
and interruption qualification. Early return CFG handling needs separate
verified source marker schedule. Current source/evaluator cost is not
proof of candidate speed, and a rewrite of donor into nested form does
not show original admission. Larger-host tests include real XTS source
and profile/alloc route parity, checked exact schema, defaults/negative
gates, all observer/cleanup/interrupt paths. If positive route witness
fails or forced marker does not distinguish, defer and propose precise
observer mechanism, no unsafe inference. No actual implementation on
this host.

## Result

Pending.

### One bounded checker-directed spelling correction, before runtime

Both exact checker pairs initially exited2 with six identical diagnostics:
two each missing-module-doc/missing-public-doc on the two private exported
module sources, and check.field-access at the last operand `zero` of
`let _ = 1 / zero`, then check.missing-return on fail_tag. The next
line starts `.Type`, which continues the preceding expression as a field
access rather than a target-typed tail. Correct only by adding mandatory
module and declaration comments to both identically spelled nominal modules,
and explicit `return .Type` after the unchanged division in fail_tag.
Original main SHA-256
804e733159fdbcd2e89fe2fb350d199aa26e3b6fda236ef8bec0f9253c1cc892,
original module SHA91e6ac52bc836cb156b35cc5821594d8cde5e07ed3ee6775c936fc51306c37f7.
Do not change inputs, body shapes tested for rank, or eager failure oracle.
No runtime executed; one corrected checker attempt on each exact release.
