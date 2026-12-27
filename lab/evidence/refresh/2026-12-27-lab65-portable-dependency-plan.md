# LAB-65: exact offline portable dependency partition

Decision: **feasible canonical semantic dependency plan for the real measured XTS/XLD pairs and the real mixed-role fixture; activation HOLD**. This is a meaningful implementation substrate, not a runnable image or proof.

Source and inputs: see preregistration, LAB28/36/41/48/57/64, exact shipping4201 binary/prefix2099 and original four whole images, six original manifest/image pairs including fixture. Frozen controller SHA652ebd48… and corrected SHA94f98edd7d56fbd6f0224ce418e89644bfa7e1d03ca031ec95c0a5cc1c563517. No compiler or executable run; exact immutable inputs only.

## First failure and decisive correction

First attempt refused before corpus planning because both original XTS manifests matched the image's relative operands after projecting through the caller root. Actual manifests contain identical `./src/core/locations.xsh` and other relative paths; their recorded absolute canonical targets are different A/B. A portable name alone cannot authenticate its producer's resolution. Original failure retained, no false acceptance. Prospective approved ANCHOR-AMENDMENT.md requires exact root-anchored canonical target for every positive file/repeated row, source-slot match for first file, repeated target must already exist, at least one positive anchor. Alias/outside origin/mismatched slot refuses. Actual corrected association single candidate per original image; both wrong-root relative manifest controls refused. No additional identity assumptions. This is matching existing receipt structure, not independently verifying fresh disk inode/digest state.

## Plan equivalence

| Recorded dependency / plan evidence per arm | XTS | XLD | Nominal mixed-role fixture |
| --- | ---: | ---: | ---: |
| source slots (root-bound / fixed embedded) | 27 (25 / 2) | 125 (123 / 2) | 2 (2 / 0) |
| manifest negative `-` rows | 44 | 296 | 0 |
| file `f` rows (one ordered per imported source) | 24 | 122 | 1 |
| already admitted repeated `a` rows | 43 | 531 | 0 |
| internal stdlib `s` rows | 2 | 2 | 0 |
| external held rows | 0 | 0 | 0 |
| selected root-bearing Name header partitions | 93 | 161 | 3 |
| fixed-spelling Name digest partitions | 1282 | 2130 | 10 |
| path-bearing pooled rows A→B | 24→24 | 127→127 | 2→3 |
| exact logical role edges | 9701 | 8216 | 16 |
| module / nominal / ordinary literal edges | 2126 / 7575 / 0 | 6202 / 2014 / 0 | 8 / 6 / 2 |
| independently classified body root-prefix spans A→B | 268→268 | 447→447 | 5→6 |
| canonical plan A/B | equal | equal | equal |
| residual outside typed prefix spans A/B | equal | equal | different, expected |
| opaque original manifest layout hash | differs | differs | differs |

All six exact image/manifests SHA verified before decoding. The original manifest projection flag 0 in each (complete). Source digest bytes are unchanged recorded BLAKE3 values from source headers, not recalculated liveness or proof. Manifest typed row order is preserved exactly; original missing paths are a BTreeSet, not independently reconstructed temporal/search order. Actual roots equal length in corpus; residual SHA computed in memory by reading original bytes between independently typed prefix spans (no emitted modified bytes). Verifies all observed path-prefix differences accounted for on these four images, not arbitrary path equivalence or other unseen path domains.

Exact canonical plan SHA-256 (same for both arms):
- XTS: ff509c80dac62d21eca2d51b79c6a24dd0bf0bd179cc2c67c41819bcc7734406; residual 46efbfc025cf91eb0064578cb976cca907db884a33be2e3ffb8f739230ba2ca4.
- XLD: 633bb13fac69c684b3703eaaea3f626de186fe3b814644954072a2f3936b4015; residual 027d7291a4e288dbb7ffcb9f35b10ac243849b1a946c19510e4be38ed6f56f28.
- Fixture: 1cd069f36eded335243bbf45ecb89eef46d53715d1dd850bbb1921f2cee01386; original residual A da936100… / B 47191859… intentionally unequal (physical string pool split). Ordinary literal exact bytes independently checked by digest, not residual.
- Exact raw full run SHA d3e776577525a1970a8a53fb7e804a91c843b7ff4bf00eced2a50cd926319813. Durable grouped canonical plans reconstruct full exact plan hashes independently via verify-archive.py; all reconstruction checks green, no image output. 21 finite synthetic controls green, including malformed manifest/role/prefix/ordinal/root-boundary/digest/collisions and new-root name-sort ordinal shift; controls address this model only, not a general admission verifier.

Roles from LAB48/57/64 actual selected typed fields, checked against original u32 body word/segment and header/source/map entry identity. Each logical edge excludes physical pool/name ordinal from identity and uses source slot + typed module or nominal suffix + stable decoded role/row/occurrence. Opaque Name spellings and exact literal bytes preserved by hash (not enough to reencode: actual bytes would be required on product). All candidate source owner paths must map uniquely to an actual source digest slot, rather than merely matching root prefix. Current code never uses global substring replacement. Exact body physical offsets consulted only after typed provenance, no search for symbol words. Unclassified observed root-prefix span rejects. No observed outside dependencies here; future aliases/parent traversal/outside roots refuse or remain held.

## Actual mixed role is the decisive counterexample to naive relocation

Fixture helper source slot1, nominal Failure:
- A pool index5 has literal ExprStr at instruction0 and nominal ExprError.family_identity at instruction15 sharing identical producer bytes. Identity count 2 → explicit `split_required`.
- B pool index5 still contains exactly the original ordinary A literal; B pool18 holds relocated nominal family. Literal length59 and SHA bde904a2e2d5c193ad9889e8794bc68b2b11c5052c784f76f9cdf68d9736d9cf unchanged, including canonical_defaults.String literal. Path-looking literal is not converted to current logical source slot.
- Actual canonical Name namespace helper and nominal Package/Failure remain role-bound source slot1. Logical role edge equivalence across both arms survives pool index split naturally. All three Name symbols have verified typed uses from LAB57/64; not exhaustive proof of all uses.

This demonstrates a concrete need for per-use typed remapping/splitting even when same-origin old bytes coincide. Prefix substitution, copying pooled bytes under different root, and "all path-prefixed string rows are metadata" are wrong. A/B equal plan does not imply raw bytes identical in fixture.

## Prescriptive implementation contract for the next larger-host lane (not run)

1. Introduce an explicitly versioned portable semantic representation **separate from existing sealed path-specific image/cache key**. Stable dependency identities: current loader-produced logical relative source slots with exact digest, source order, root/search topology, module/nominal role, current executable/build feature and preloaded-symbol membership/order; opaque literal values and runtime path-sensitive facts remain distinguishable. Source labels/absolute origin bind current activation, not arbitrary archival filename. No format downgrade or old image key collision.
2. Centralize role-aware traversal in existing checked `ImageCodec` and packed shape descriptors (not a second handwritten production decoder). Writer emits typed use-site partition for source/module paths, nominal declaration identity, canonical Name ordinal, opaque strings/bytes, including canonical_defaults t-tag vs s-literal. Validate every emitted role, exhaustive reader/encoder walk and source mapping; reserve/decode exact bounds before allocation. Use semantic symbol identities to rebuild sorted Name table from actual destination spellings, check preloaded membership and duplicates then reindex explicitly typed positions only. Retain independent raw typed-word/role comparison as a regression oracle. Intern String use-site partitions separately (literal original bytes vs metadata from current root); avoid mutating shared pooled rows with mixed/unknown role. Refuse unhandled role, source or layout collision.
3. Use current actual resolver to re-establish current entry operand/projection, ordered module probes including negative observations, source/map/physical canonical identity and dependency digests, not the old manifest layout digest. A normalized manifest model is only advisory evidence; negative sets do not capture complete search semantics. Initially admit regular self-contained roots with identical logical closure; alias/hardlink/symlink, outside roots, changed canonical source ordering, cross-feature/prefix, ambiguous source or dynamic interaction fails closed to current preparation. Source-path observable functions, relative names and error source identity must use the new current source map. Keep existing same-path fast cache route and failure behavior.
4. Materialization gate: exact exhaustive codec roundtrip/no-op and typed reindex, then destination-bound Full verifier, live resolver and source-digest validation, model-to-real activation binding exact image bytes, executable, scope/CLI/driver. Never load arbitrary changed image or reuse prior proof. Fresh proof only after actual Full acceptance. Both malformed/missing/stale/wrong-role injection and source slot/name/opaque literal collision must fail cold/no output side effect.
5. Qualification: actual unmodified pinned XTS and XLD from current sources in A/B unequal-length roots, mixed fixture above and LAB36 relative/symlink/shadow/retarget/cache controls, byte-identical outputs/status/diagnostics (current real paths), canonical symbol-order change, stale/corrupt/unknown roles fallback. Then matched LAB28 performance cold/off/same-path hit/portable hit with exact recorded actual source pin and input; preserve product semantics and same-path latency. LAB28 cross-checkout full preparation ~6.9s XTS/~3.5s XLD vs warm ~0.13/0.14s was motivating measurement, not a saving observed by this offline model; require actual >50% reduction in avoidable cold prep beyond noise and no same-path regression. Product source work requires owner authorization.

HOLD activation in every archived plan: examiner has selected reference coverage, not exhaustive role exclusivity/unselected all codecs or known fresh source/probe state, and cannot certify new proof or safety of arbitrary reencoding. No XSH source edited, no executable or image generated, no cache files changed. Use assets/lab65-portable-dependency-plan/ (original + corrected controllers, explicit amendment, summary, canonical grouped headers/symbols/edges, exact archive verifier) to reproduce this result from prior immutable evidence. All published plan path labels are logical root-relative metadata; literal path byte digests are retained rather than private path text.
