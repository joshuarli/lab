# LAB-86: resolve the opaque mixed-role relocation differences

Status: preregistered; no new result.

## Question

LAB-80 preserved all original bytes but its mixed-role fixture has ten differing residual body bytes, so opaque copying is not a portable encoder. Can the actual decoder distinguish these by source-defined typed wire roles and account for every differing byte without replacing strings or recognizing ordinal values heuristically?

## Frozen material

- XSH source and published product `4201fdd5ccafb958839a81aa25558a671ed31d9c`; use the existing immutable LAB-73 fixture A `0509f00bf717093790faebd6145e0f19d0327693267d1123c328336c02079606`, B `06c1d2fdb9d9bcd9fde0c08852a54bd90fafc46782f6ca6efcd7f34f61dd6fed`, no runtime executions.
- LAB-80 result `a194250eaef72e3b07def3f01039afcd87c817197d63ae42fc0e9451d62be020`; residual `72c0a0b134f1b858c68e57207512038f97554a6699c7d8607a3ccd74726d54bd`. Exact known ten body offsets in both arms: 1680, 1704, 2200, 2256, 3952, 3972, 4132, 4144, 4556, 4572.
- Existing LAB-48 prefix and middle descriptor, LAB-57 typed shape scan, LAB-64 suffix and semantic scan, LAB-65 dependency plan, LAB-73 corrected analyzer and LAB-80 envelope controller, all frozen SHA inputs. Same actual LAB-28 XTS/XLD and LAB-73 unequal XTS/lookup images as LAB-80 for subsequent cohort check.

## Gate before any interpretation

First perform a bounded read-only structural section/frame walk of both original fixture bodies, anchored to the existing exact encoded header and pool boundaries, using RawFullRows and the already validated codec readers. This is an offset ownership map only, not a semantic classification. Require exact table count/row range/section endpoints, and full body endpoint including semantic and run-state suffix. For an extra-word offset identify containing instruction/pattern/value/stage/driver row and/or exact block range only from declared payload/table data; reflexive numeric matches are not evidence. Preserve overlapping frame owners if present; refuse unsupported/ambiguous mappings.

Then prospectively register the narrowly required field/choice descriptors of the containing codec regions *before* typed role execution, source-derived from program_image.rs, schema.rs, shapes.rs and actual builder/reader methods. Read all rows in those selected sections, not only the ten positions; validate exact row/frame endpoint, reference domain, one-based String ID/NONE (presence only if declared), and independently compare actual SHA256/length of referenced String values. Include controls for equal numeric words in unrelated scalar slots, truncated frames, invalid tags/ranges and out-of-bounds/zero references. Do not choose a role based on whether its values happen to match.

If all ten sites have provable typed roles, test the exact same descriptors on the remaining original real XTS/XLD/lookup pairs. Require independently matched complete role/value identity, preserve ordinary literals and distinguish actual mixed-row split; remove newly typed field spans only from the prior opaque body partition and report exact remaining counts/hash/length/equality. Do not claim exhaustive codec coverage from zero residual differences. Otherwise stop at first unsupported/ambiguous role with exact location and source contract.

No new compiler, image mutation/reencoding, image loading, old-proof reuse, production change, or raw private artifact publication. Read-only Python, bounded (max 64MiB image and 350s per decode), compact hashes/controllers/role evidence only. No timing claim.
