# LAB199 stage 2 — bounded typed record lists and ordinary foreach qualified

Stage2 is a research convergence compiler dependency checkpoint on exact
landed Stage1 and LAB202 #213 (`360b0527be7e525e4c0c056a8f73ea79395ca4be`),
not complete TR or a product language expansion. Common source changes are
only `schemas.xsh`, `pipeline.xsh`, `parser.xsh`, `function_parser.xsh`, and
`control_parser.xsh`. Landed lexer `4a829353d121d262f9e1ef5dd7409f621fc5b72c`
and numeric `0ee40dd5bc3c4d67865d0a845375323c43d79311` unchanged. Exact seven
blob/SHA identities in `combined-source-manifest.tsv`. Native source, host,
release and economy claims are out of scope.

A typed homogeneous `List[record]` is **not a leaf**. A validated ordered
record DAG's fixed row count is the very same bounded shape recurrence used
by Stage1 validation. New list build/length/index/from-end instructions bind
schema/stride metadata to that recurrence; canonical existing Stage1 field
rows concatenate without per-element headers. Internal contextual literal
and empty list, call/return, immutable snapshot-once ordered foreach over
List[Int]/List[record], lexical item shadowing, break/early return qualify.
Bound ≤16 record elements ×≤256 rows =≤4096 rows (not memory bytes, throughput
or retained allocation); old flat List[Int] storage/1024 cap and old range
lowering unchanged. One explicitly marked oversized record-list literal
parser route permits up to existing function512 tokens/64 opens only if the
ordinary envelope and each element respect old bounds and typed lowering
has actual record-list context. No general old Int/nonnested grammar widening,
no alias/list-record-field/observer/constant/conditional/typed-local/equality
breadth or arbitrary iterator scope. Original maxshape non-list expression
stays explicit held scope; an independent immutable-child ordinary witness
qualifies maximum 4096 rows, no substitution for original.

## Actual receipts

| Gate | Qualified result |
|---|---|
| Frozen product reference | 53 independent ordinary sources ×2 routes =106 observations; 76 ordinary success executions, 4 well-typed runtime faults, 14 valid product scope outputs, 12 malformed checker-only refusals. Original 50 plus add-only3 retained, source and product oracles unchanged. |
| Stage2 actual model | 53 ×2 budgets ×2 outer routes =212 observations. 37 ordinary typed successes, 2 runtime index faults, 6 malformed checker-only and 8 explicit scope holds; all admitted cases all 4 modes and ordinary/explicit4096, same consumed fuel at explicit16,384. Old four admitted Int-source Program/result/fuel rows exact across arms. Maximum shared-child build returns15, consumed650 logical PCs. Snapshot reassign returns656667, wide record list with Int leaf returns16. |
| Typed/representation audit | Independently checked 39 emitted Programs, 84 functions, 1,858 PCs, 1,797 typed CFG edges, 3,301 initialization facts; 87 new record-list ops, Run5/Count2/Packet2/Atcap256 exact stride, max4096 rows and 8 empty builds. All 29 owned check-only Program controls ×2 outer routes: six cert-positive, 19 verify/cert rejects and four verify-positive/strict cert rejects; malformed Programs never executed. |
| Whole unchanged TR | All 12 exact contains-only subset wrappers now qualify. The original 69 full unchanged family wrappers still compile-only refuse at the later entry/constant boundary in both routes; no whole-family or default full acceptance claim. |
| Prior Stage1 and historical | All 29 Stage1 sources, one previously authorized scope-extension source, prior 69 full-family held, Stage1 owned/legacy controls raw exact. All 35 historical chunks ×2 routes equal Stage1 accepted raw (1,567 per route, including exactly the already-approved nested scope positive; other 1,566 original rows remain unchanged, 11 old holds). Per route 1,302 success,189 runtime,2 cap,63 refusals,11 holds, 4,479 exact mode comparisons,5,972 default/explicit4096 equalities, zero errors. No new historical scope reclassification. |
| Previous LAB194 | All20 bounded prior donor/feature/additional arms (516 source observations), 4 type/fuel and 6 earlier lexical/direct controls exact. Prior 38 elevated full/default32+6 cap holds, subset24+11 no-schema, feature12+1 range hold explicit. |
| Integrated LAB202 | Direct Lexed498/direct prefix669/fixed4402 ×2 outer routes, four selected source cohorts ×2 mode/fuel observations raw exact to LAB202 accepted. Matched ordinary interruption baseline/candidate both routes: four completion controls `completed`, each of four owned signaled runner exits3 empty stdout/stderr. No runtime security boundary or broad cancellation claim. |

The two prior actual host checker refusals are retained exactly: same-Int
`RecordShape` constructor required named arguments; pipeline compact
subscript subtraction needed spacing. Both corrected under explicit narrow
amendments, no algorithm, type, limit or source-oracle change. Initial smoke
and final exact composed source raw equal. No hidden retries or false passing
first checks. The sole approved Stage2 model hold amendment is the original
`list-max-row16` inherited parser-wide non-list expression, actual pinned
product result15 retained; separate independent positive shared-child
boundary frozen and product-observed before model execution.

Raw [verified summary](verified-summary.json), [initial evidence](receipts-initial.tar.gz)
16 files SHA256 `7dc85f50cfb3f284e7dfac92b19b109d53531940f2c9810fa65b020d0274d832`,
[full evidence](receipts-combined.tar.gz) 498 files SHA256
`8d643303ccbf7da6e5356e605f5e6086f3fc7af71a44e8c43e433dcdf9bd3229`.
Separate donor [reference packet](donor-reference-packet.tar.gz) and
[add-only packet](donor-addonly-reference-packet.tar.gz) preserve original
frozen input and actual product reference/baseline manifests, without
reconstructing raw observations. Actual prior archive/input/source
materialization independently verified with exact landed LAB202 source.
Stage3 must address original constants/typed conditionals and chained tail
control separately before qualifying entire unchanged TR closure. No
allocation/CPU/wall/RSS or product/native/attack claim.

The [independent reviewer report](independent-review/INDEPENDENT-REVIEW.md)
(original manifest SHA42e647f8, report SHA b3ef8662) independently rechecked
all 128 prior raw observations (70 historical,44 other prior,14 LAB202) and
matched interruption receipts. Its [portable appendix](independent-review/PORTABLE-APPENDIX.md)
changes only two read-only launcher path roots, and reviewer reran all four
Python audits with original stdout exact. Exact portable [packet](independent-review/packet.tar.gz)
SHA256 `a0af741fdaba39775a9817726c64d240658d010c590e9555d95b4865a0eecdbd`,
portable reviewer manifest SHA256
`f6b8396ad74797a5e42050b54687bb6b2b066c7057cac8e155c838f150182440`.
