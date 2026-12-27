# LAB199 Stage2 — prospective fixed-stride typed record lists and foreach

Before common source edits, root approved a prospective **representation-only
amendment** to the frozen Stage2 donor witness proposal, not to case/source
oracles. Baseline exact landed Stage1 `740ceb6d9b8b8247ec3c0f94c3cdabbf8f763dad`
(#212), all seven blob/SHA identities in `baseline-source-manifest.tsv`.
Prior Stage1 original and one authorized historical superseding scope gate,
all prior old/shuf/lexer/numeric qualifications remain immutable. The donor's
original 44 source witnesses and add-only two Str leaf witnesses stay exact;
actual pinned XSH product refs/selector baseline must complete before edits.
No LAB202 lexer or numeric source edits. If LAB202 lands, compose exact
qualified lexer and rerun the combined actual semantic gate before publication.

## Canonical representation

The existing Stage1 finite ordered nonrecursive record DAG admits each field
as leaf (Int/Bool/Bytes/List[Int]/Str, **one** FieldValue) or a prior record
(one nested header plus fixed descendants). Consequently the precise number
R of physical rows for a given record schema is static independent of values;
R >= 1, <=256. Reuse this same recurrence for validation and element stride,
not an independent unchecked metadata layout. `List[T]` only when T resolves
to an admitted source-local **record**, separately from `leaf` (never add
List[record] to `schemas.leaf`). New lists preserve same `Value`/`FieldValue`
exported record shape: `kind` is exact `List[T]`, `fields` concatenates each
canonical Stage1 record's exact fixed R rows in source order, count stored
canonically or derived from rows/R, empty legitimate with same exact list type.
Index projects slice `[i*R..(i+1)*R]` into Stage1 record value; no extra element
headers/span or independent type authority. Maximum 16 elements ×256 rows =
4096 rows (earlier tentative 4112 included now-removed element headers).
This is bounded research representation, not payload bytes, RSS or efficiency
claim: leaf vectors have variable-length payloads. No List[record] as record
field/variant/error payload/optional/Result ABI, no nested/general List types,
no structural alias conversion, no direct record-list observer. Existing
flat List[Int] representation, 1024 cap, ordinary old operations and exact
prior record/other Program bytes untouched. New record-list instructions
carry exact schema type only where necessary; typed checker independently
binds build/index/count metadata to validated schema and fixed R, not hostile
input parsing or execution. Source-produced list records all canonical and
same type. No arbitrary direct execution of owned malformed Programs.

## Source and lowering scope

`List[T]` record headers, contextual homogeneous literals incl empty, internal
call/return and declaration/inferred binding only as demanded by ordinary
frozen witnesses. Positive and negative indexing preserve existing logical
index distinctions, runtime invalid/out-of-range classification explicitly
witnessed by pinned production. Explicit cap16; 17 scope-held, no truncation.
`for item in expression` with typed List[Int] or List[record] evaluates the
iterable expression exactly once into hidden immutable local snapshot, obtains
its length once, forward index and immutable lexical loop binding, nested
break/return/empty and shadowing preserve existing CFG/init/fuel semantics.
Preserve old `for i in range(n)` exact syntax lowering; no two-arg range or
arbitrary collection/iterator breadth. No constants, typed locals, Int
conditional or alias expansion. Same complete 69 unchanged TR wrappers still
held pending remaining original donor semantics; isolated unchanged contains
subset only is a legitimate qualified stage if all exact wrappers succeed.

## Mandatory evidence

1. Verify frozen donor 44+2 source inputs and actual pinned product refs
(default/forced both); all malformed source check-only, never execute; actual
product scope-hold valid output classification not a model admission demand.
No silently changing original cases or assumptions. Baseline actual admissions
recorded prior to source changes. No heavy run overlaps LAB202 or other lane.
2. Stage2 all source cases both routes, both explicit 4096/16384 and all four
modes where admitted, ordinary default=4096 preserved and exact consumed fuel
across budgets when complete; actual runtime index error witnesses typed and
observed, any scope holds distinct. Actual 46-case donor typed result/exit
oracles and exact contains-only subset. No conflate with whole TR qualification;
no source-name shortcut.
3. Independent actual Program type/stack/slot/CFG/init facts for new ops,
canonical instruction operand channels, explicit schema-derived stride, cap,
wrong owner/metadata/list/element/return checker-only mutations on owned
research fixtures. No malformed IR execution/exploitation or security claim.
4. Prior exact Stage1 full ordinary29, named authorized single scope extension,
20+legacy check-only controls, 69 compile-only current downstream holds;
1,566 old original rows exact + one already-approved Stage1 positive, all 11
holds, 1,567 old total /4,479 modes /5,972 explicit-default parity. Prior
LAB194 516 observations (38 elevated/default32+6 holds; subset24/11 no-schema,
feature12/1 range, 43 controls), four fuel/type controls, six lexical/direct
and LAB201 4,402×2 exact. No additional reclassification without explicit
prospective approval. If new LAB202 lands, verify exact combined relevant
lexer/direct gates, preserve initial source proof and use combined source.
