# LAB-64: exact semantic Name-reference walk and cold suffix

Decision: semantic table and selected additional typed reference inventory qualified for the existing corpus; **not** a production portable encoder or proof.

Source and immutable input identity as preregistration/LAB-57. Reused exact LAB48 controller SHA a5010989… and corrected LAB57 controller SHA 06436975…; shipping prefix independently established 2099 in LAB-57 (not local GNU variant2131). Initial frozen controller SHAe9240bd2… failed before any source data or synthetic gate: string slice of frozen LAB57 comment used period instead of exact semicolon. Preregistered correction d63f89b4, exact one-line marker only controller e5f5ca857ba344486afd50d156ca2132a997f0b2670b30568403e2f83210001b. Preserves original failure and all decoder/acceptance logic. No process compiled a new executable or ran a modified image.

## Exact source-defined suffix and bounds

From independently known LAB48 pool start decoded both contiguous range pools and byte pool end; then walked every RawFullRows suffix field in declared order and semantic tables, followed by exact ScriptDriver and ImageRunState tail. No search for numeric symbol words or guessed table offsets. All four original artifacts passed, with exact final endpoint and complete normalized A/B anchors and delta reference rows equal. Actual shape details:

| Per A/B arm | XTS | XLD |
| --- | ---: | ---: |
| Byte pool end | 15904872 | 9555118 |
| Prepared regexes | 26 | 2 |
| Prepared constants | 948 | 3362 |
| Prepared schemas | 25 | 1 |
| Wire enums, module plans, registered calls, links | 0 each | 0 each |
| Location rows / sources | 51666 each | 46287 each |
| semantic start | 16643378 | 10207157 |
| TypeTag and TypeData rows | 592 | 914 |
| type extra words | 961 | 1386 |
| SignatureData rows | 795 | 1041 |
| SignatureExtra words | 7888 | 11275 |
| actual SignatureWord.parameter names | 1827 | 2691 |
| shapes / shape_fields Name | 231 / 864 | 307 / 1367 |
| semantic end | 16695806 | 10282319 |
| exact body end after script/run tail | 16695812 | 10282333 |

All TypeTag roles selected exactly per program_image/shapes.rs: ErrorFamily, ErrorFacet, Tag and ErrorVariant lhs; ErrorVariant and Nominal rhs. Signature parameter words selected at start+3+effects+3*k, with correct raw TypeId one-based bounds, effect words declared 0..6, parameter flags and exact length / word budget; all signature payload lengths sum to table size (not a separate proof of interval disjointness). Complete shape_fields is direct ImageCodec::Name, not a numeric payload search. Decode checks source span dimensions and typed sections; it is **not** the whole XSH verifier (e.g. registered RuntimeOp validity, checker equivalence, arbitrary semantic type legality not established by this examiner). Several cold codecs had zero live rows, so their nonempty/variant behavior is not tested here.

## New root-bearing canonical Name-reference delta

| Typed body role | XTS | XLD |
| --- | ---: | ---: |
| LoweredTagValue.type_name (cold prepared constants) | 440 | 361 |
| Semantic.TypeLhs.Tag | 62 | 40 |
| Semantic.TypeLhs.ErrorFamily | 0 | 5 |
| Semantic.TypeLhs.ErrorVariant | 0 | 15 |
| Semantic.TypeRhs.Nominal | 4 | 0 |
| **Distinct new body positions** | **506** | **421** |
| root header entries with these new references | 66 | 45 |

Combined with LAB-57 selected positions, total observed independently typed root-bearing Name positions are 8,057 XTS and 3,456 XLD per A/B arm; all 93/161 root header entries already had a typed use in LAB57. New SignatureWord parameter and shape_fields rows decoded all actual names (no root-prefixed occurrence in either). Complete delta TSV one normalized copy per A/B, exact per-arm list/hash/anchors in summary.json, no duplicate historical reference blocks. Raw combined delta JSON SHA491d3d51e078e0afc807cf7acbc6217c13f5f7433f8235db11e090e1d396b7f6. All 11 synthetic tests pass: fixed typed semantic roles, raw numeric collision not accepted as Name, truncated semantic, illegal tag, shape range, incorrect signature count/effect/type, bad dynamic symbol, recursive target and statement-block malformed kind.

Actual LAB48 nominal fixture now identifies previously held Package: semantic TypeRhs.Nominal raw2101/index2, row6 (A body4917), and Failure raw2100/index1 TypeLhs.ErrorFamily row9 and TypeLhs.ErrorVariant row10. Both A/B actual frozen source-bound images, each separately decoded to exact final body endpoint. Ordinary path-looking literal remained separate in previous LAB48 runtime+codec result; no new runtime invoked. With LAB57's actual helper namespace reference, all three root-bearing fixture symbols now have known typed roles.

## Packed role completeness boundary

Source definitions of remaining Name-bearing payloads examined: full/schema.rs instruction/pattern/driver schemas, full/decode.rs nested LoweredCompTarget, LoweredCompQualifier, LoweredAssignStep, LoweredErrorExpr, LoweredRunOperands/_Env, LoweredTopLevelSlot, full.rs Value and stage schemas. Delta checker walks exact selected rows including recursive record target, assignment Field, error facets, run environment and driver Let/LetRecord/SignalHook; no root-bearing symbolic references in these selected new packed rows.

Actual per-arm new packed visits (XTS/XLD): StmtAssignPath 368/710, ExprListComp 204/155, ExprMapComp11/0, StmtLetRecord25/19, StmtForRecord4/222, ExprError4/197, DriverLet133/947. New packed Name fields actually consumed: AssignPath.Field336/473, CompTarget.Record.field72/442, DriverLet.target133/947. Other newly described run/driver variants had no actual row, ExprError facets had zero actual Name occurrences. LAB57 already covers direct FunctionName/QualifiedName/record/tag/field, pattern nominal/field/facet, value record/tag, driver use/assign and named prefix/middle schema roles. Stage declaration carries scalar/raw, strings and expr/stmt IDs rather than embedded Name fields. Verify every additional nested shape on product implementation, not inferred from absence in these workloads. Source-defined `Name` vs raw `u32` critical: e.g. FullLink.namespace/member are raw IrStringId (full.rs intern_links intern_string), not canonical symbol IDs, and semantic ShapeId/TypeId/effect/other numeric words must not remap.

Next implementation gate: a source-level codec reencoder must use actual encoder logic or full independent shape verifier end-to-end, including all selected and unselected shapes and cold variants, typed strings vs direct symbol vs literal values, complete source path inventory and current resolver; alternative exact typed no-op roundtrip comparison across source relocations. This independent examiner has not walked all non-Name-bearing rows and does not prove role exclusivity or general decoder soundness; zero-row/unselected shapes remain held, as do actual proof regeneration/live verification, portable image execution, user authorization and economics. No code changed in XSH and no new proof reused.

Evidence assets in [lab64-semantic-symbol-roles](assets/lab64-semantic-symbol-roles/): original controller and import amendment, marker-corrected controller, summary, exact A/B-equal new-reference TSVs and full fixture rows. See LAB-28/41/48/57 for source corpus/pin lineage, body path occurrences and mixed ordinary literal distinction. 
