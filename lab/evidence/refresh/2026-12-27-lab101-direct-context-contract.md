# LAB-101: direct/context domain source contract and observed qualification

Decision: **all formerly unclassified source descriptor entries have explicit source-indexed dispositions; selected actual direct String and ID domain controls are qualified on this frozen corpus. Full portable encoding/activation remains held.**

LAB-94 accounted for every observed packed frame and word but stopped at contextual and nested direct semantics. This experiment supplies a complete disposition table against the exact prior manifest, joins the four previously missing declarations, and independently visits actual direct conditional fields on the same ten immutable original XSH images. No executable image output, altered image loading, runtime execution, proof reuse, compiler/product changes or timing.

## Source contract (complete disposition, not complete verification)

- 110/110 recursive raw-u32 context descriptors in LAB-94 have distinct exact field/variant keys and explicit domain/representation/conditional ownership, source Git blob, line range and SHA256. No unlisted field may silently use a generic scalar policy. Structural source ownership, simple index/offset/bitmask meanings and contextual binder/semantic words are separated. Each disposition remains marked source-indexed, requiring owner/semantic proof unless separately observed below.
- 54/54 custom ImageCodec implementations have exact prior source-body digest and explicit wire/child policy (e.g. inline UTF8 String vs canonical Symbol Name; SourceId whole-map or module-layout ordinal; Span byte/UTF8 bounds; TypeDefId closure ordinal; explicit owner/scheme-callable and effect canonical first-use identities; registry-pinned IDs; count/order/duplicates; nested schema/constant/CLI choices). Their recursive/domain verification is held, not inferred from source names.
- Four exact direct source joins closed: actual `src/sema/types.rs::Type` 55 source-defined variants and exact existing wire ordinal/field arity/name order; actual re-export aliases in `full/schemes.rs` to SealedOperationBinding2, SealedMethodBinding3, WrapperBinding2 variants (not same-name test/registry enums). Recursive codec semantics remain separate.
- Seven extraction controls pass (mapping missing/extra/duplicate, unknown custom disposition, exact four joins, Name/String distinction, explicit map order).

### Important context-dependent roles

1. `FullSchemeField.name` is not uniformly a lexical field: exact owning range chooses record/override field spelling or `TargetVariant` nominal **family**. A destination must use per-use role when resolving interning/remap (source builder `schemes.rs:1059–1090,1578–1608`, verifier `verify_schemes.rs:854–860,1452–1498`). 
2. `FullSchemeSchemaChild.name` is an IrStringId only for Field/CallableParameter; for UnionMember it is a zero-based position and for other component tags it must be NONE. Same numeric word can mean different domains. The wire field must be lifted to a tagged domain recipe, not inferred from its name or magnitude.
3. `FullMaterializationEdge.name` is an IrStringId for parent Record/Module; other parent shapes require NONE. `FullMaterializationNode.leaf` only Callable, other NONE. Exact parent and ownership are required before selecting domain.
4. `FullSchemeTypeNode.first/second` depend on type tag: one-based semantic TypeId vs zero-based scheme relation/monotype/type/validation index, owner-local binder/row ordinal, fixed zero, or NONE. `FullBlock.owner` instead is one-based function identity or high-bit one-based driver-step identity (or NONE). Raw marker/ordinal equals a valid String ID by coincidence, not meaning.
5. `FullCapture.owner` is an optional source-module owner String separate from capture name and lexical binding identity. Actual corpus shows this path identity is important; previous LAB-86 visit did not cover it.
6. Map order follows **semantic key order**; BTreeMap/Set encoder iterates Ord and decoder rejects duplicate key (does not independently enforce input order); packed FxHashMap specifically sorts key spelling. Name preloaded rank plus dynamic lexical comparison and raw String pool insertion order are different domains. Changed destination identity or interning must determine remapped keys/order; preserve literal path values and all fixed nonmetadata bytes.

## Actual immutable corpus gate

The selected visitor followed existing independent full-body prefix/middle/suffix section and pool endpoints and all selected direct source-defined row/variant counts. String field reads check exact word offset, nonzero one-based valid range and optional NONE only in declared contexts; source-module owners bind exact source labels/slots, fixed spellings SHA+length, root-qualified nominal identity only when exact source owner is unique. Conditional schema component fields enforce role before interpretation and separate absence from value. The selected simple ID checks include high-bit block driver owner versus function owner, driver root, parameter cold indexes sorted unique, instruction starts range/order and semantic slot facts. No numeric scans.

| Pair | Direct String/optional positions per arm | Present String values per arm | Root owner identities per arm | Selected ID checks/arm | A/B selected identity+count parity |
|---|---:|---:|---:|---:|---|
| Unequal mixed fixture | 49 | 38 | 4 | 62 | exact |
| Unequal lookup | 12 | 8 | 2 | 13 | exact |
| Unequal XTS scanner | 103,575 | 102,838 | 975 | 52,579 | exact |
| Full XTS | 120,223 | 119,062 | 1,774 | 97,016 | exact |
| Full XLD | 56,766 | 55,367 | 4,840 | 81,123 | exact |
| Combined per arm | 280,625 | 277,313 | 7,595 | 230,793 | all exact |

561,250 direct String/optional positions across both arms, 554,626 present value reads and 6,624 optional NONE. A further **152,540 distinct conditional inactive schema-child names** were checked NONE (not included in 561,250 String/optional count), and 461,586 selected simple ID checks. Zero selected identity mismatches in all five pairs; complete same logical-site key sets and matching count maps. The root-owner refs are 15,190 combined: 6,028 FunctionMetadata.owner, **3,932 FullCapture.owner**, 3,750 BindingIdentity.owner and 1,480 DriverProgram.owner. Every root owner resolved to unique actual source slot, not guessed from an ordinal or raw text. Conditional schema child actual: 497,326 Field-tag names (String) across both arms. Fourteen offline independent controls pass incl one/zero-based distinction, optional NONE, scalar collision versus String, absent/unknown schema tag, owner overlap/bounds, order/duplicates and truncation.

**Unobserved/held**: *zero SchemeTypeNode rows, SealedOperation rows, materialization rows, nominal scheme-validation, scheme field, named scheme application-argument and other corresponding instantiation domains in these original images*. The source role contracts above are useful implementation inputs, not actual qualification of those branches. CallableParameter/UnionMember schema-child roles were synthetic-control/source only here; no real union ordinal success or owner-scoped binder legality proven. Direct source roles for links were also unobserved. All other source-indexed context/recursive semantics still require destination semantic proof; the 230,793 count is selected direct index/bit checks per arm, not all generic IDs or actual complete owner validation. Derived source map and exact receipts are independent of any future compiler implementation.

## Reproduction

`assets/lab101-direct-context-contract/` contains source controller `contract.py`, selected observer `observe.py`, exact generated disposition `contract.json.gz.b64` (gzip Base64 ASCII, reconstruct with `base64 -d contract.json.gz.b64 | gzip -d > contract.json`) and exact `result.json`. Only generated source-backed table and normalized receipts are archived; original image bytes not published. SHA256:
- contract.py `75398d46e1f0586bf4b5e5860253911238bb79e134366b9f6d01715226011a60`.
- contract.json (119,649 bytes) `546990f1065801adf42154dff4e34ca9f9c5a5d022735d69d3e0fd2e7413c6ad`.
- observe.py `b6f6ffd18039d4887bd3e6cc4a87f4b4cb61f29c89b29c4b0629112a532592fe`.
- result.json `ab02aaa102d350b88ed6618437693533f79e4fed952d58e1450a86f19e8d6aec`.

Exact source table command: `python contract.py EXACT_4201_GIT_TREE NEW_CONTRACT_JSON LAB94_SCHEMA_JSON LAB94_EXTRACT_PY`, reads pinned Git object source and validates prior manifest. Actual observer positional args: frozen LAB48 decoder, LAB57 corrected decoder, LAB64 import-fixed decoder, LAB65 anchor-fixed decoder, LAB73 original experiment directory, new result JSON, LAB73 corrected analyzer, LAB73 analysis-fixed JSON, LAB28 original experiment directory, LAB48 middle census JSON, new contract JSON, LAB94 generated visitor result JSON. Bounded350s, actual prior snapshots and hashes checked, no XSH execution.

## Lean existing-Rust integration contract

Use existing `ImageCodec`, raw_full_rows/image_structs/image_enums/image_type and packed shape macros as single source of truth. Add a generated field-path/role visitor with explicit domain annotation on raw contextual u32 and custom nested field variants, compile-time/source-table exhaustiveness, not a shadow production decoder. A role declares domain, option/sentinel, range owner and conditional tag, fixed/relocatable identity and key ordering. Distinct wire shapes identify Name versus String rather than numeric intersections. Make role validation fail-closed on unimplemented or unsupported tags/codec decisions (including unobserved variants), and preserve actual string spelling/stable source slots until ownership resolved. Generate relocation plan and reorder dependent domains using provenance; a source image's existing proof is not destination proof. Require actual new destination serializer/decoder and independently generated verification, with malformed/context-confusion/unknown-tag/duplicate-map/stale proof/same basename/alias and negative-probe controls, original literal and path observability, source-slot source digest and full owner-domain consistency. Qualify unmodified actual XTS/XLD plus genuine generic scheme/nominal/materialization/UnionMember workloads before permitting whole-entry portable activation. Source catalog and actual direct-domain gate are now concrete, but no production merge or timing claim follows.
