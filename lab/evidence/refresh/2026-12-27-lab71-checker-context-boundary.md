# LAB-71 result — real checker context counterexample

Disposition: executable boundary found, **not a current XSH bug**. Keep LAB69 graph identity as candidate oracle, bind ArgsDomain and validated real resolution/context; no checked-state reuse or production changes. Root/sibling constructor and effect context controls did not show observable leakage. Pending LAB34 exact shipping phase telemetry.

## Actual qualification

Exact fixture prereg f0719df4 and gate 4c0d06d; fixture JSON SHA256 `7acc40ccf58e4a0c863f83eb59c75d74627b72eb54628bf076595f990e1f0762`. Real published static Crabc4201 xsht SHA07bf…20d9. All 10 cases pass, **20 actual processes** (paired real loader graph + checker on same source path, cache off). All source manifests remained byte-identical within each operation. Memory floor 1,572,864 KiB, min available 5,055,016 KiB. No fixture execution, native run, compiler build, timings or source repin.

Original harness SHA700bd2ac… exact A completed graph0/check0 (no diagnostic); it stopped only on an incorrect empty-stderr assumption. Source-proven stage-summary normalization amendment committed 7d8f2481 before B–J and parent approved; original raw A preserved, not rerun. Resume script SHA2c4392c2… accepts exactly one check summary line with the named ordered stages, removes only for diagnostic comparisons. No timing result claimed; all other stderr would fail. Source hash and exact graph JSON, raw stderr, machine diagnostic stdout retained.

| Case | Context | Real graph/check outcome |
|---|---|---|
| A | original root/sibling generic constants and inferred effects | 0/0 no diagnostics |
| B | root Box[Str]→Box[Bool] constant only | graph byte-equivalent, 0/0 no diagnostic |
| C | earlier sibling Box[Str]→Box[Bool] constant and inferred probe fs→pure | graph byte-equivalent, 0/0 no diagnostic |
| D | original root caller explicit fs changed to [] | 0/2 exact effect violation |
| E | new earlier `lib/schema.xsh` with `Box[T].value: Str` | 0/2 six expected imported constant/type diagnostics; graph resolves common to changed winning path, root/peer remain original |
| F | malformed earlier schema | 2/2, graph no JSON, load/parser errors at common and selected schema; no fallback to previous winner |
| G | exact A restore | 0/0, exact graph/status/diagnostics (raw nondeterministic summary retained) |
| H | root main List[Str] varargs | 0/0 no diag |
| I | root main List[Bytes] varargs only | graph exact H, 0/2 one imported diagnostic |
| J | exact H restore | 0/0 exact graph/status/diagnostics |

A/B/C actual imported owner `lib/common.xsh` SHA bf917d99b7c504c3d94a432c8e4e64bc2fe3a7d8adceac345479e6bf6f267ddc and `schema.xsh` exact digest in per-case manifest. The common graph edge remains `schema` -> schema.xsh, with same ordered graph for all three contexts. Common uses owner-local parametric record construction, named-argument and field shorthand, prepared constant, explicit Int typed caller, inferred filesystem effect and stream. Root/sibling alter independent constant specializations while sibling changes inferred effect; no diagnostic changed. This is bounded absence of *observable* variance, not equality of all unpublished internal facts, and not safe reusable checked proof.

D actual diagnostic `check.effect-violation`, main.xsh 7:54–73: effect fs required by common.exists absent from caller's declared effects, note call chain witness -> common.exists. This confirms the inferred exported effect participates in consumer checking independently of linked record fields. E actual `check.const` at common:4 and five type-mismatch diagnostics at lines 4,7,9; F actual parse.module-load common line2 + parse.expected-token selected lib/schema.xsh line3 expected schema closing brace. Both demonstrate real resolver-occluded different meaning; exact prior graph winner trust is unsafe.

### Direct counterexample: argument domain

Only root main signature changes from List[Str] to List[Bytes], same pathname, exact same imported closure and exact bytes of argshared.xsh `765e30275e368bbf3372b426cdb37a977141a0f8d830e63e8fcaed5bb96f41ae` and shared schema. Actual root graph H/I identical and no other import or source edit. H passes. I emits exactly one machine diagnostic:

```json
{"code":"check.type-mismatch","severity":"error","message":"type mismatch","file":"argshared.xsh","start_line":4,"start_column":39,"end_line":4,"end_column":43,"labels":[{"style":"primary","file":"argshared.xsh","start_line":4,"start_column":39,"end_line":4,"end_column":43,"text":"expected List[Str], found List[Bytes]"}],"notes":[],"helps":[],"fixes":[]}
```

The imported return body `args` is exactly the labelled span. This is a direct current checker counterexample to **graph-only** checked-unit identity. It is already protected by ModuleRecordKey.args_domain (module_record.rs:27–36; explicit current test at :957–1004), not a newly found current production defect. Future stable unit key and portable normalized facts must include argument domain derived by current checker from entry main declaration, including imported alias path (module_driver.rs:221–235 and test :2967+). Root shape/domain can determine imported semantics even when all reachable imported bytes/edges are equal.

## Sharper safe boundary

LAB69 source no-go remains valid for *owner-bound record portability*, but broad global semantic dependence is unproved. RecordShorthandIndex::records_in (infer_return.rs:75–89) explicitly restricts shorthand IDs by view source_ids except all_sources. PreparedModuleFacts::prepare_owner (module_record.rs:619–666) merges visible owner/dependency bindings/constructors, records prepared constants and projects owner source; replace_instance_facts (constants.rs:785–787) swaps Arc instance-table storage, not a declared semantic global namespace. Bundle-wide cache shared identity can be benign memoization, not automatically grounds to invalidate every unit on root/sibling ctor change. Current A/B/C tests find no semantic leakage on chosen fixtures, including earlier sibling effect context. Don't falsely count these negatives as safe global context proof.

Minimum experimentally justified key: exact source+resolved transitive dependencies + fresh resolution winner and negative probes/alias identity + ArgsDomain + role/typed checking schema/compiler/stdlib, with owner-local contextual facts preserved and validated. Root/caller shape itself still independently checked. Inferred callable effects and resource/stream origin inputs must be attached to exact declarations/dependencies and imported fact rows; current accumulated effect/origin prefix and root constructor instance table cannot be reused across owners unless dependencies and normalized symbols/arena facts are established. Existing CheckOptions and exact scope remain admission conditions. Last-resort conservative complete-root context bound until actual dependency completeness, not universal cache invalidation as an endpoint. Existing Full verifier, exact source validation, failure/fresh fallback unchanged. No evidence yet for a portable checked-state implementation, incremental checking cost saving, or a speed claim.

## Durable receipts

Fixture SHA as above; exact final result SHA `0788404b16443390704ffcced8298819d3094e995ea660e45c3d289a0fe3952e`. Lossless raw 73 files in four readback-exact envelopes: positive d04726d15498d07f27d23871c13beabc9831a6a7 (42), negative 70a42f5b851123b4c2559ab6f8ace8ace2004211 (21), args 11c96254ec14f39129e9b282d4b0a9a8fdf530a1 (7), summary bd0bf1aad8612ad569914d4b28fdb5f8f153f8f3 (3, including before-correction result). Per-case exact source hashes are bound by each retained manifest.
