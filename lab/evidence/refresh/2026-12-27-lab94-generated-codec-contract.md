# LAB-94: generated source contract and complete observed packed-frame coverage

Decision: **qualified generated offline source/shape contract for observed corpus; whole codec and portable activation held.**

This advances beyond LAB-86's individual ten sites. An independent offline extractor derives declarations from pinned exact XSH Rust source `4201fdd5ccafb958839a81aa25558a671ed31d9c`, not numeric word contents. Its manifest drives a recursive shape visitor over all ten immutable original images from LAB-80/86 (mixed fixture, lookup, XTS scanner, full XTS, full XLD). A separate provenance-checked function-body audit visits all remaining packed words. No executable image was constructed, modified, loaded or executed. No existing proof was reused, no new compiler/product build, no product change.

## Mechanical contract

- 23 exact Git source blobs, all pinned SHA/Git blob in generated manifest.
- 116 ordered RawFullRows declarations, 9 ordered semantic fields; exact existing prefix/middle/suffix body boundary checks against source declaration order.
- 80 ImageCodec image_structs, 24 image_enums (including image_type), 28 unit-enum groups and 54 source-indexed custom ImageCodec impls. Field type/ordinal/tuple/variant/source provenance emitted where direct source declaration uniquely resolves.
- 243 packed row tags (150 instruction, 17 pattern, 46 stage, 10 driver, 20 value), 23 nested packed schemas, primitive WordRole map, closed/double-word types, exact declared vector block codecs and explicit custom source shape policy. Stage/driver/value ordinal equality independently cross-checked with ImageCodec unit-enum tables.
- Four direct source definition joins still held: `Type`, `schemes::FullMethodBinding`, `schemes::FullOperationBinding`, `schemes::FullWrapperBinding` (missing/ambiguous/nonstandard declaration parser, not necessarily broken product). 110 unclassified direct u32 context-domain descriptor occurrences remain in the generated recursive field-tree manifest; 54 custom ImageCodec bodies have source identity but not independently executable generated semantic codecs. Do not equate a declared type or a bounded wire frame with complete relocation role semantics.

The first mechanical source manifest preserved an incorrect conservative traversal-order label for generic FxHashMap. The prospectively registered actual visitor refines it authoritatively: `impl_fx_map_codec` sorts Arc<str> by actual key spelling; decoder rejects duplicates. The visitor validates strict byte spelling order and duplicate refusal in that known map domain. BTreeMap with MapKey/value-domain semantic comparison remains a separate qualification requirement; raw ordinals are not key ordering. The exact generated manifest remains preserved, with authoritative refinement described in the prereg and visitor.

## Actual original-image gate

All revealed rows and independently observed section/count/order endpoints passed. Both arms show identical actual packed-row/tag counts, role counts and visited-word counts. 135 distinct observed tags of 243 source-declared tags; unobserved variants do not get runtime coverage credit. Four LAB-86 independently known packed String sites matched generated roles in each mixed fixture image.

| Original pair | Rows/arm, all shape-visited | Extra words/arm | Initial generated visit | Independently outer-body words | Unvisited after both |
|---|---:|---:|---:|---:|---:|
| Mixed fixture | 70 | 255 | 249 | 6 | 0 |
| Lookup | 7 | 31 | 29 | 2 | 0 |
| XTS scanner | 82,607 | 269,861 | 265,897 | 3,964 | 0 |
| Full XTS | 137,361 | 450,462 | 443,673 | 6,789 | 0 |
| Full XLD | 114,941 | 392,620 | 384,483 | 8,137 | 0 |
| Combined per arm | 334,986 | 1,113,229 | 1,094,331 | 18,898 | 0 |

**669,972/669,972 observed packed rows and 2,226,458/2,226,458 physical extra words have source-defined structural role coverage** across all originals. The first visitor covered 98.30% of physical extra words, then the independent outer-body audit exactly accounted for the remaining 37,796 words: 6,238 function bodies (one count word plus exact statement-tag IDs, owner exact one-based function index, flags statement+function-body, no shared/duplicate block, result NONE, no overlap). Declared row/block range gaps and overlap: zero before and after. Distinguish complete actual shape/word coverage from full verifier domain checking and typed relocation identity. For example, known `WordRole::Raw` has context-dependent semantics; dependent domains are recorded as such, not claimed valid solely by being a word. String/Bytes/Location one-based bounds and Expr/Stmt/Int/Bool/Pattern/Stage/Value zero-based bounds and canonical symbol bounds are tested; other roles still need exact domain and owner checks.

Selected initial generated physical roles per combined arm: Expr241,923; ChoiceTag151,301; Location126,280; Slot118,178; Count91,237; BlockId88,597; Symbol65,729; Stmt41,328; String34,368; Raw32,365; BinaryOp30,393; Function15,378; Pattern13,697; AssignOp12,013; Int7,757; Type6,369; Bool4,920; Constant4,902; BindingIdentity2,938; Value2,840; ChildProgram740; RuntimeOp344; Bytes285; Stage276; LoweredType48; Regex48; Schema39; EndDistance35; DeferKind3. The body audit adds 3,119 count words and 15,779 Stmt words. The exact result lists dependent semantic constraints held, distinct row counts, top-level raw section byte lengths and role counts for every image.

Seven extraction controls (including structural duplicate/missing type handling; pin predicate/ordinal comparisons are source-level checks, not actual mutated Git checkout tests), thirteen visitor controls (malformed option/choice/count/bounds/tag, role collision, block bounds/kind, shape unknown held, String-key map duplicate/order and canonical dictionary collision/order), nine outer-body controls (owner/flags/category/extent/count/overlap) pass. No externally malformed image was loaded; controls are offline synthetic word fragments and source schema comparisons.

## Reproduction packet

`assets/lab94-generated-codec-contract/` contains `extract.py`, `walk.py`, `bodies.py`, `schema.json.gz.b64`, `result.json.gz.b64`, `bodies.json`. The compressed Base64 text files are generated schema and audit receipts only, not original image payload. Recover with `base64 -d schema.json.gz.b64 | gzip -d > schema.json` and corresponding result file; verify exact SHA256:

| File | SHA256 |
|---|---|
| extract.py | f2994224d7eced8858aa11ffc160bb3300415398d5d34efce00f6b16113b4df4 |
| schema.json (542,205 bytes) | 084d6a110cc53c06c99bb464aa6940a4ec8c24bf1bc112625b0d1918599bf46a |
| walk.py | d164d5f1f2b9746e6c3fafb63dbedb3a1b878af0ccc64b69c47646ad620e7e80 |
| result.json (185,658 bytes) | 274b0b94f525e23fd493d1de6dae4742b0d5c374032d30f90c21bbd736dcd55e |
| bodies.py | 341561c652c0bef6251cfc15324f7a46f5cc5eb47780499e9216c94a4625773b |
| bodies.json | 8960dac00213583b1ab35c1999e899b5d655f2b8ab588a6928e7492d39281eae |

Extractor invocation: `python extract.py EXACT_4201_GIT_TREE NEW_SCHEMA_JSON` (checks exact commit and uses Git object sources rather than dirty worktree). Visitor positional inputs: frozen LAB48 decoder, LAB57 corrected decoder, LAB64 import-fixed decoder, LAB65 anchor-fixed decoder, LAB73 original experiment directory, new result JSON, LAB73 corrected analyzer, new schema JSON, LAB73 analysis-fixed JSON, LAB28 original experiment directory, LAB48 middle census JSON, LAB86 result-fixed JSON. For bodies.py same positional inputs but result destination changed, plus exact walk.py and frozen generated result.json. Each original digest and prior decoder/result identity checked; bounded350s per corpus invocation. No source snapshot/private raw original image bytes included.

## Larger-host implementation packet

The source-generated catalog is an architectural scaffold, not a production alternate decoder. **Use the existing Rust declaration macros as the single source of truth**: extend `ImageCodec` and packed PayloadWords/WireRole visitors to produce field-path-specific relocation targets along with wire shape and explicit order semantics. Existing packed shape visitor already identifies Shape::Word(Symbol); a source-owned equivalent should emit every observed domain and explicit typed String identity constraints (role refinements separated into contextual owner/source slot, fixed lexical/literal, shape/count and dependent ID). Resolve the four direct definition joins and all 110 unresolved recursive raw field-context descriptor occurrences; audit custom codecs and tagged branches before admission. Use the measured full actual extra-word partition as a regression oracle. Never interpret unknown word values as addresses/Strings just because they lie in an ordinal range. All 243 declared tags, including 108 absent from actual original corpus, need targeted source-defined and malformed-path controls (not merely observed rows). Context-dependent raw scalar/ID distinctions, String literal vs nominal owner, source labels vs physical paths, canonical Name and String interning reorder/split, alias/negative-probe invalidation, MapKey-dependent order, and fresh destination verification are mandatory. No image activation or generalized portability claim until all these are executable, independently checked and actual unchanged XTS/XLD destination tests pass. No speed estimate beyond existing LAB28 preparation economics.
