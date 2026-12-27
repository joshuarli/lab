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

### Actual result — 2026-12-27 UTC

Corrected controls blob f1fc9aaa14574bb03fdcac29280a49b0d88887cf,
SHA-256 9d2e7f426961a160a74986b2040d2701f659f95f735273a4ba0c45ff26598501;
the two module sources are byte-identical blob
d7711b31c9cbe643885f6bbbf7962ec3c288636f, SHA
b0d46f3168ccf1a8069613d9266a10813075cf7041f97d820f1213dde88f2f1a.
Distinct module identities are verified by actual equality/require
controls despite identical variant names and source. Both corrected
checker arms exited0 on the one allowed syntax retry.

All 8 actual profile runs had complete true, zero dropped/omitted hooks,
expected exact successful stdout or fatal status3, all preregistered
function call totals and exact source/call spans. Each ordinary release
and its requested forced-frame partner observed the same call totals.
The complete actual observed scalar route counts, however, include two
**failed preregistered positive predictions**, not a green admission
matrix:

| Target (success fixture) | Calls per run | b293 ordinary scalar | 4201 ordinary scalar | Both forced scalar |
| --- | ---: | ---: | ---: | ---: |
| step_int | 25 | 25 | 25 | 0 |
| step_bool (computed comparison argument) | 25 | **0** | **0** | 0 |
| int_rank_early | 25 | 0 | 0 | 0 |
| int_rank_nested | 25 | 0 (not assumed) | **0** | 0 |
| meaning_rank | 26 | 0 | 0 | 0 |
| meaning_nested | 25 | 0 | 0 | 0 |
| tag_bool | 25 | 0 | 0 | 0 |
| tag_return | 25 | 0 | 0 | 0 |
| int_default | 2 | 1 | 1 | 0 |
| tag_default | 2 | 0 | 0 | 0 |
| alias_eq, payload_eq, wire_eq, nominal_eq, dynamic_eq, require_meaning | 2 each | 0 | 0 | 0 |
| tracked proc | 2 | 0 | 0 | 0 |

Explicit `int_default(5, 3)` has 1/1 ordinary scalar entry on both
releases, omitted `int_default(5)` 0/1. This is an exact distinct
callsite receipt, not a general conclusion about all defaults.
All nominal/alias/payload/wire/Any/default semantic assertions passed;
actual argument order first then second on successful tracked ranking.
On all four fatal profiles actual fail_tag called1, meaning_rank called0:
the second argument's division-by-zero occurs before entering even a
ranking whose first tag is Unknown, exactly at controls.xsh:48:11–19;
no stdout and scalar entry0. No unsupported reruns or changed
experimental route expectations to manufacture a positive result.

The [eight actual route receipts](2026-12-27-lab44-route-controls.jsonl)
contain complete/status/hooks, exact source/callspan/text/counts of
each targeted site (including all per-mode totals), report digests and
actual diagnostic. Source/executable paths normalized only at executable
message. 32,804 bytes, blob bd334f6424a92186f3b86391bee080c5203f08e6,
SHA-256 82ad5be0a4041b35964331c920231baeb10ec4ba227c8dd1208976ff9aeb8b0d;
unnormalized local raw receipt SHA
aab3631afd2ab97edb8b2485d29c682848698b1be150b61d97d49291abe43cb7.
The positive step_int and supplied-default observed scalar plan entries,
together with forced0, demonstrate the published witness works.
They do not prove arbitrary Bool/integer shape admission.

Four actual 4201 trace reports also match profile outputs, status and
stderr exactly, including fatal. Full ordered selected trace event
identity (event ID, parent, depth, kind/name, full source and definition
span) was byte-equal between ordinary and requested forced modes:
success 446 events, identity SHA
cd05598591e2d77e373921ef84d70caa7da61167636b27873d1d0a0defcafc7f;
fatal 7 events, identity SHA
9b5a07665c1ba553264b2f57a5c39951d0e3a7ee2db068848ccb9587e686d9b4.
[Trace report status and digests](2026-12-27-lab44-trace-controls.jsonl)
blob 76c0c319c5bdcc06283fddcc7161d6046a9b801c, SHA
cc5004734a7d426651e306beea8ba221c81d94e85dec33511c54f832738e8ff8.
[Common compact trace identity projection](2026-12-27-lab44-trace-identity.jsonl)
453 rows, selected file/start/end offsets instead of full span objects;
blob 6ef862c80bfff66fe0c1579450d3d01c78f3da5c, SHA
693312eac787d97b35fdff9511b2ae7b86d5d08cab296a28601d7ae5bbb92fbf.
No timers, trace duration or payload identity inference. No actual
coverage or OS interrupt cadence qualification from these trace controls.

### Why the two positive predictions failed; exact bounded source gates

- Step_bool call span bytes2651..2667 is `step_bool(i < j)`. Current
  scalar_calls.rs:2144–2157 direct Bool argument admission requires an
  in-place operand and decoded ExprView::Bool literal or ExprView::Param
  slot. A computed comparison is outside this exact direct-site admission
  shape. That is a concrete source-side candidate refusal seam for this
  call, not evidence that all Bool helpers are refused. Other evaluator
  paths may still execute it, and the profile does not report refusal
  reason. Int default supplied calls prove simple supported caller
  operands can take the route.
- Integer early rank has multiple preceding postfix conditional returns;
  current compile_body accepts only supported preceding Let/LetInt/LetBool
  forms, so the original meaning_rank donor would still need a separate
  control-flow-shape admission even with Tag header support.
- Integer terminal nested rank at bytes2739..2760 is also 0/25 on both
  binaries; a plain if-expression resemblance is not sufficient. Current
  MAX_STEPS=31 (scalar_calls.rs:27) and compile_expr_inner decrements
  it on each visited expression (1221–1239); compile_short_circuit
  compiles both operands with the same finite budget. The straightforward
  five conditions have two simple comparisons (3 nodes each) plus
  three two-comparison ORs (7 each), and six arm values, i.e. at least
  33 visits before additional branch wrapper nodes, if lowered to the
  expected expression tree. This is a concrete **possible budget
  blocker**, not proof of the exact prepared-image refusal; neither
  route counter nor source alone identifies actual row layout.
  Other control/header/argument checks may also reject. Do not increase
  MAX_STEPS or replace source with a new predicate to hide this
  failed experiment; an exact prepared-row admission-reason witness is
  needed on a future approved build host.
- Both tag param and tag return are independent header/layout blockers.
  Narrowing this would not automatically admit nested or early donor.
  In the existing verifier, full.rs:10111 tag_variants_have checks
  declared variant layout; full.rs:14469 validates prepared Tag owner,
  declared variant and field count/type. Any proposed fieldless plan
  needs the full closed family with at least one declared variant and
  zero payload fields across all variants, exact checked owner on both
  arguments and return, exact variant identity, no wire mapping initially,
  no optional/Any/generic/unknown types, payload, erased or mixed owner,
  no skipped defaults, no hidden capture/resources. Runtime
  value_matches_static_type and default validation remain intact; do
  not use the coarse LoweredType::Tag representation check as proof.
  Unit tag interning bounded by 64 is an implementation cache, not pointer
  equality/ordinal semantic authority. Preserve existing semantic equality
  (owner/name/wire/fields) and canonical value materialization.

### Decision: defer enum scalar plan and broader shape changes

The existing actual observed route witness suffices; no new observer
instrumentation patch is needed for this question. But the frozen
positive predictions for computed Bool argument and terminal integer
rank did not hold. Thus **defer** a standalone enum scalar-plan
candidate despite LAB39's bounded ordinary allocation evidence.
Source-proven header exclusions, unsupported early prefix, possible
integer nested budget/control restriction and direct caller argument
constraints are separable. A "Tag equals integer" coercion or simple
enum header toggle is neither a proven implementation nor load-bearing
delivery path.

If a larger-host lane reopens, first obtain the exact prepared
instruction/call-site admission reason for the unchanged deposited
rank shapes; retain this negative baseline and positive Int control,
do not export an alternative as product success. Then qualify only a
small ground nominal fieldless-tag body independently (closed
schema, exact owner/variant constant/read/equality/return, supplied
arguments only, existing checks and no pointer/ordinal conflation).
A separate validated branch/early-return lowering must retain original
statement/decision events, operand evaluation order, first-fault and
argument defaults, especially tracked/failing second argument, and
actual poll/interrupt/defer/cleanup behavior. Keep current observer
fallback if events cannot be reconstructed. Prove each new admitted
route on actual XTS rather than only synthetic nested source, with
native/ordinary product output, true profile route and independently
attributed ordinary allocations plus quiet-host benefit. No compiler
build, source patch, current product edit, new model or timing claim.
