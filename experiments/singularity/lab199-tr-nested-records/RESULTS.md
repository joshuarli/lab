# LAB199 stage 1 — bounded nested records, qualified

**Scope:** research convergence compiler only. This is a staged dependency
checkpoint toward the unchanged TR Count/Run library selected in
[LAB199](../../../lab/lab199-tr-count-run/RESULTS.md), not completed TR
admission, product language expansion, or a performance claim. Only
`schemas.xsh` and `pipeline.xsh` change from the current common compiler.
Ordered prior-declared record DAGs support typed internal construction,
projection, calls/returns and same-kind equality through canonical preorder
field rows, depth ≤4 and expanded rows ≤256. Existing flat `Value`,
`FieldValue`, Program and flat record instructions retain their representation.
Nested output/Result observer, typed record lists, constants, foreach,
conditional extension, same-shape cross-schema alias conversion and typed local
annotations remain outside qualified stage1. Hidden Bytes are refused at the
observer; the experiment's bounds are not production language semantics.

Final tested common source is the exact Stage1 composition with landed LAB201
#211 `8e9b3d8fb7563f88ed37c268cf1ef64979851e71`: lexer blob
`65667d2c2a6e430e8820e95de9d543d70805dd7a`, numeric blob
`0ee40dd5bc3c4d67865d0a845375323c43d79311`, and the seven source identities in
[combined-source-manifest.tsv](combined-source-manifest.tsv). Normal Git
readback verified the only common source change since the Stage1 baseline
anchor `8bb824e4b7f150e5bd83d306756d937b1ba54ee6` was that exact LAB201
lexer. Its direct fixed-prefix runner/tail/4,402-source fixture blobs also
matched the immutable preview. Official XSH 4201fdd5 pinned Linux x86-64
Crabc executable and checker digests are bound in reproduction scripts.

## Actual qualification

| Gate | Result |
|---|---|
| Pinned production reference | 12 ordinary typed positive cases ×2 host routes exact, 5 malformed checker-only cases ×2 refused, 12 scope-hold cases ×2 checker-observed (7 checker-admitted and 5 refused per route); held/refused sources were not executed. |
| Stage1 source | 29 cases ×2 budgets ×2 routes =116 observations; all 12 positives agree in all 4 modes, ordinary/explicit4096, and same consumed fuel at 16,384. Five malformed refusals and 12 explicit model holds (no instructions). Both budgets' raw output byte-identical between isolated Stage1 and final LAB201 composition. |
| Current full TR library | 69 unchanged family wrappers compile-only, **all still refuse `entry`** (later first refusal after nested schema admission; source-level constant boundary). Both host routes exact. No full-family acceptance or claim about yet-unreached operations. |
| Owned internal compiler checks | 20 check-only Programs (3 positive checks, 17 rejected), plus original LAB143 nested-schema-field check-only rejection, both host routes exact; malformed Programs never executed. |
| Independent source audit | Actual ordinary Programs: 12 Programs, 23 functions, 196 PCs, 174 edges, 83 init facts; 14 nested build/16 nested field operations. Independently verified bounded ordered schema DAG, typed transfers, metadata, init/CFG facts and held output. See reviewer packet. |
| Superseding historical gate | 35 chunks, 1,567 cases, **1,566 original source rows byte-exact**; precisely one intentionally old valid `scope-nested-type` refusal deliberately extended by ordered nested schema admission. Actual pinned product 1 both routes, new model all modes both routes both explicit bounds, exact source. 1,302 successes, 189 runtime errors, 2 prior cap holds, 63 retained refusals, 11 historical holds, 4,479 exact mode comparisons and 5,972 default/explicit4096 equalities, zero errors. |
| Earlier LAB194 evidence | All 20 bounded prior donor/feature/additional arms (516 source observations), 4 type/fuel controls, and remaining residual hold domains exact raw. Prior 38 elevated complete, default32/6 budget holds, subset24/11 no-schema holds, feature12/1 range hold remain unchanged. |
| Integrated lexer/numeric controls | 6 prior lexical/direct prefix observations exact, LAB201 direct 4,402 ×2 raw exact. No new allocation, timing, RSS or throughput measurement. |

Original scope pretreatment raw `scope-nested-type` refusal, first attempted
Stage1 historical failure (one differing row, not a passed original gate),
and root-authorized one-row prospective superseding gate retained in
[SUPERSEDING-GATE.md](SUPERSEDING-GATE.md) and exact receipts. The original
historical test file is never rewritten; the derived fixture changes one
oracle field only, verified in the runner. All remaining 1,566 old source
rows and eleven existing holds are byte-identical. No fixture-specific source
path or arbitrary cap scaling. Experimental bounds and no-schema/Int-tail,
range, alias and typed-local holds remain explicit.

[Verified summary](verified-summary.json) and [independent review](independent-review/INDEPENDENT-REVIEW.md)
were independently obtained from actual raw emitted Programs/receipts, not
reconstructed output. [Initial raw archive](receipts-initial.tar.gz) contains
194 files before its index, SHA256 `44274bfee6f13d4efeef1bf16dcec38217e2241b189bf6cee4285f91a55b5122`;
[combined raw archive](receipts-combined.tar.gz) contains 298 files before its
index, SHA256 `dd0b5aea0e799b7fd22116c070c32fcc89b5a59db68a1d5249b8558f03317572`.
Only private scratch path prefix in the pinned product diagnostic JSON is
normalized (`REFERENCE-NORMALIZATION.json`); actual Program/result/fuel and
all old gate stdout bytes are unchanged. The independent reviewer packet's
manifest SHA is `41f455fd0c07c189bf42d4d700ff9ad86033f2887b30ac2d22ed7a126ce39673`.
No native/production/compiler release or hostile-input execution/security
boundary claims. Next stage must explicitly qualify typed record lists,
then remaining exact donor operations at existing bounds before reporting
whole-library convergence.
