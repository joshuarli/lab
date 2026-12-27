# LAB-57 receipt: shipping canonical symbol roles

Decision: advance the **typed symbol role inventory** for whole-entry design; do not authorize relocation, decoder mutation, or production cache reuse.

Exact prior image corpus: LAB-28 four receipts, XSH 4201fdd5ccafb958839a81aa25558a671ed31d9c, exact published x86 static xsh SHA256 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d, XTS296bb334 and XLDa18d27b6. The examiner reads existing images only; no new runtime workload or compiler invocation. LAB-48 exact header/body/section locator reused by content hash; the prior decoder, not an XSH verifier, supplies structural boundaries. Offsets below are relative to image body after source-digest and symbol headers.

## Rejected first attempt, corrected shipping identity

The first catalog used a locally generated GNU verification table count 2131. Although that decoder's raw lists were stable A/B, actual typed spellings were impossible (path-bearing names interpreted as short tag variants, and many import namespaces as nominal type names). Its supposed 92/93 XTS and 131/161 XLD attribution is **invalid**. No source change, no evidence of a product bug. The generated table's 21,573-byte full text blob SHA74ac84ec04290d561e0d3f6d1276f250edc694cefe88ed6eb59ef2c3d365c0b9 is absent from the actual shipping binary. Source registry has feature-dependent `tools` / `native-tests` entries. Exact local count is not a portable format constant across build features. First controller, rejected summary and amendment are retained.

The preregistered independent reconstruction used the exact source-defined first 40 immutable core names and their padded little-endian range records as unique anchors in the pinned ELF, walked contiguous positive ASCII ranges, checked uniqueness and sorted remaining names, then reconstructed complete rank and open-addressed spelling-hash arrays using the pinned build.rs algorithm. **All full static arrays matched uniquely**; count = 2099, text 21,331 bytes. This did not optimize over corpus reference matches.

| Actual static region | File offset | SHA256 |
| --- | ---: | --- |
| names byte pool | 1834560 | e9c3377c51077ef11efb2cb63df25012bab38d6a0d491d93bf5f005d164e9404 |
| 2099 range records | 1495820 | 0591af4f053657b840fa2045ef541718fe7ae250835fe2fcda79dd7ae1989e44 |
| reconstructed rank | 1475236 | 93731167e6c0eff8f3fbd417aaffe0a9f95961bfa86f855687641f60cb49de94 |
| reconstructed 8192-slot hash table | 1479434 | 2f36439ee0c3212030f90ab7660d86d096d12ad93cc0c8d4f69a2f2dda07792d |

The same frozen actual LAB-48 A/B nominal fixture independently verifies typed import names: raw 2106 maps to header ordinal7 `helper`; 2108→9 `make`, 2109→10 `package`; two export namespace words2099→0 exact physical `helper.xsh`. These are verified by source fixture and complete typed driver Use + export payload shape, not by readjustment of ordinal guesses. The helper Failure nominal family is found in both checked/declared Error owner rows; Package remains not identified by this partial scan. LAB-48 had already executed and verified six runtime invocations including unchanged path-looking ordinary literal; no fresh workload was run here. Literal pool and canonical Name are distinct representations.

## Corrected selected typed reference audit

| Role (per A or B) | XTS | XLD |
| --- | ---: | ---: |
| root-bearing header symbol entries with at least one identified reference | 93/93 | 161/161 |
| exact distinct body word positions | 7551 | 3035 |
| selected packed/direct row visits | 166180 | 68712 |
| all refs consumed in selected roles (preloaded/non-root included) | 39239 | 28473 |
| ExprTag.type_name | 2475 | 196 |
| PatternTagTest.type_name | 1014 | 39 |
| PatternTag.type_name | 1362 | 585 |
| PatternErrorTest.family | 0 | 5 |
| ValueTag.type_name | 1 | 7 |
| DriverUse.generic_callable.namespace | 482 | 1650 |
| checked_pattern_variants.tag.owner | 413 | 178 |
| declared_pattern_variants.tag.owner | 413 | 178 |
| checked_pattern_variants.error.owner | 0 | 15 |
| declared_pattern_variants.error.owner | 0 | 15 |
| Type.Validation.Nominal.name | 216 | 0 |
| Type.ErrorFamily.name | 0 | 1 |
| Type.Tag.name | 1175 | 166 |

Exact A/B normalized individual typed occurrence records, indices/roles/row contexts, offsets and unknown lists are identical per real consumer. Static prefix proof and corrected controller discriminate fixed prefix, dynamic first/last, out of range and max u32; malformed choice, block ID, trailing/short shape, truncated Type and raw numeric collision all passed. Exact typed schema endpoints from LAB-48 checked independently. Full results raw JSON SHA b6fe82093953a9b36c0d8df1bea76813eae357b0620911037910d81054ce3880; complete normalized selected-corpus typed occurrence rows archived as TSV numbered chunks. Both A/B lists are identical, so one list per corpus plus independently serialized list hashes and image hashes in corrected-summary.json. Fixture full rows separately archived. No binary published. No altered image loaded.

## What is now known and what is held

LAB-48 established all observed root substrings in four image bodies; LAB-57 now gives **an independently typed use for every path-bearing canonical symbol header entry of those same images**, a stronger but non-exhaustive result. It does not enumerate every use, prove role exclusivity, or classify arbitrary images; many selected role families intentionally produced zero path-bearing references. `packed_symbol_positions` also walks unselected instruction/pattern/stage/value/driver payload shapes, and semantic TypeLhs/TypeRhs/SignatureWord tables; cold named codecs (prepared schemas/constants, registered calls, run state/CLI) not independently walked. The fixture Package remains held. Full production implementation must use an exhaustive real typed codec/reencoder plus source-bound live resolver and verifier, not this partial examiner. Canonical IDs are sorted by spelling: even a one-to-one path change may reorder IDs, collapse names, or change membership relative to feature-specific preloaded names. Never add a constant offset to whole image words, blindly treat header paths as exclusive namespace identities, or transfer old proof. A format/provenance binding must include actual preloaded symbol membership/order (and executable identity) as well as image schema and source identity. Role split/refusal for mixed ordinary literal/nominal paths remains required from LAB-41/48. Full verifier/activation, unequal-length live origins, exact unchanged consumer gate and measured LAB-28 economics remain future work.

Reproducibility inputs: assets/lab57-symbol-roles/run.py (invalid d660626a…), shipping-prefix.py (4858b366…), run-corrected.py (06436975…); use exact frozen LAB48 run.py (a5010989…), original LAB28 experiment directory, exact LAB48 middle-census.json c24682dc… and fixture directory. Static reconstruction takes exact published binary and earlier GNU generated source table cabcc83c…; the latter supplies the source-fixed 40-name anchor and rejected comparison, not the accepted shipping count. See PREFIX-AMENDMENT.md, shipping-prefix.json, invalid-summary.json, corrected-summary.json, fixture-refs.json and `{xts,xld}-refs-N.tsv` under assets/lab57-symbol-roles. Never regenerate earlier receipts under altered conditions and label them historical originals.
