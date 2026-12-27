# LAB-86: typed closure of the known opaque mixed-role mismatch

Decision: **qualified bounded offline relocation-role evidence; activation remains held**.

LAB-80's decisive counterexample is now completely explained by actual source-defined codecs. No executable image was constructed, altered, loaded, or executed; no proof was reused and no compiler/product was changed. The result does not qualify a general portable encoder.

## Exact result

The preregistered section walk independently decoded both original fixture bodies through exact endpoints. The selected codec walk then covered every tag60/106 row, every driver slot/name sync row, and every binding identity name/owner in all five original A/B pairs. It followed actual list-block edges (including error field block11), validated count/extent/kind/reserved/ID domains, bound to exact original body bytes and complete source/string pool identity, then compared fixed String value hashes/lengths and typed owner identities. All 12 synthetic controls passed; all five actual pairs have zero selected semantic-identity mismatches.

| Original pair | Selected refs/arm | Newly typed unique words/arm | Old opaque body bytes/arm | New opaque body bytes/arm | New residual A/B |
|---|---:|---:|---:|---:|---|
| Mixed fixture (unequal roots) | 38 | 37 | 6,410 | 6,262 | equal |
| Lookup (unequal roots) | 6 | 6 | 1,450 | 1,426 | equal |
| XTS scanner (unequal roots) | 1,834 | 1,741 | 12,521,146 | 12,514,182 | equal |
| Full XTS (equal roots) | 2,318 | 2,130 | 16,533,731 | 16,525,211 | equal |
| Full XLD (equal roots) | 6,686 | 4,899 | 10,112,327 | 10,092,731 | equal |

10,882 typed references per combined arm (21,764 total); 8,813 additional unique four-byte words per combined arm, 35,252 bytes (70,504 both arms). Each old residual SHA was independently matched to LAB-80 before subtraction. The remaining opaque body stream—not a reconstructed image—has the same size and SHA in both arms:

- Fixture: `6190728bdf7efc3522a7b80661179c1a68f98789e486162bb4eea667763f40be`
- Lookup: `d007b709c38633ac64badbdf859f1108c44f5825e9f952257565b32294b974f3`
- XTS scanner: `2b10fb3afbe9afbaf5834cb8652db6da610227885ccdec2ebf0eed713afbaab8`
- Full XTS: `ff5d44b40d1710bbc67ca2ea37ac39f2db5dc5f81ee9ba1e2051a5a4034baf73`
- Full XLD: `f9a37e0e935a274b8087910a0a88362c4e9e3df904442daf8e2e3da0190a5e1d`

## The ten prior opaque differences

All observed differing bytes were the low bytes of these exact typed little-endian u32 fields, not inferred by searching numeric values. Actual fixture A→B value bytes SHA/length are equal for each fixed-spelling role (source values listed for clarity).

| Body offset | Source-defined role | Logical row | One-based ID A→B | Fixed spelling |
|---:|---|---|---|---|
| 1680 | ExprError.field_name | tag106 row17 field0; block11 | 21→22 | detail |
| 1704 | ExprError.variant | tag106 row17 | 20→21 | Bad |
| 2200 | ExprMethod.name | tag60 row39 | 24→25 | display |
| 2256 | ExprMethod.name | tag60 row42 | 24→25 | display |
| 3952 | DriverSlot.name | row7 | 22→23 | here |
| 3972 | DriverSlot.name | row8 | 23→24 | owner |
| 4132 | DriverSync.name | row7 | 22→23 | here |
| 4144 | DriverSync.name | row8 | 23→24 | owner |
| 4556 | BindingIdentity.name | row5 | 22→23 | here |
| 4572 | BindingIdentity.name | row6 | 23→24 | owner |

The selected walk observes 11 raw ordinal changes, not ten: the eleventh is LAB-80's *already typed* ExprError.family_identity (row17, source slot1/Failure, zero-based String row5→19, one-based 6→20), separately recorded in LAB-80's exact mixed-row commitments. Its old literal role remains row5 with unchanged original literal bytes. The ten new words above and only these have changed in the former opaque stream. The other four pairs have no selected raw ordinal changes. The earlier all-zero-path residual assumption was false because *unchanged* spelling references also move when interning adds or splits a path-bearing row.

Implementation source and candidate conditions are pinned in [the prereg](../../../docs/research/LAB-86-opaque-string-roles.md). Error block ownership is declared by the structured error variant's fields operand; NameText method name is an IrStringId, not a canonical Name. Driver sync is a BTreeMap keyed by raw pooled name at construction; a future reencoder must handle actual change of sort order, not just word replacement. These cohorts demonstrate only invariant relative row order. BindingIdentity references must remain lexical identity-consistent with DriverSlot.name. Integer/canonical Name/Bytes words with equal numeric representation must never be interpreted as String IDs.

## Reproduction and remaining implementation gate

The asset directory `assets/lab86-opaque-string-roles/` preserves preregistered `regions.py`, `regions.json`, original `roles.py`, corrected `roles-fixed.py` and `result-fixed.json`. Original selected run refused before a pair because the loaded LAB73 definition shadowed the binary reader with a UTF-8 text reader; correction alias and newly-typed-only accounting were registered before retry. No role gate changed. Final result SHA256 `438abb78aea9b544366b6d9c4c726db12bdcbe371fa57e094a7911986fcb06d2`; corrected controller `c4288f45d41c10da1a25a7ecec08bbf52ddc7354bec3ccc3b02fa04976e68e29`.

Pass positional inputs in order: archived LAB48 decoder, LAB57 corrected decoder, LAB64 import-fixed decoder, LAB65 anchor-fixed decoder, LAB73 original experiment root, new result path, LAB73 corrected examiner, LAB73 analysis-fixed receipt, LAB80 opaque residual receipt, LAB86 regions receipt, LAB28 original experiment root, LAB48 middle receipt, LAB80 local output directory (result and original capsule payloads stay local; not checked in). Exact hashes are asserted by the controller. Use a 350s cap; no XSH invocation. Raw original image bytes are not published by this receipt.

The next substantive implementation milestone is a source-generated relocation contract for *all* String/Name roles and other typed dependent pools. The known ten mismatches are closed, but zero remaining observed residual differences on these five pairs is not proof of role exclusivity or that unselected codecs remain invariant under a new origin. Do not infer unvisited refs are safe. Generate field-level typed visitation from the same source schema/codec macros (including packed repetition/block choices and direct raw rows), validate one-based domain and mixed-role splits, reconstruct order-sensitive tables with dependency remapping, and narrow activation to newly destination-verified images with complete source manifest, negative probes, canonical owner/collision checks, and independently regenerated proof. Preserve LAB36/LAB73 alias/negative-lookup/diagnostic constraints, reject unbound roles or unsupported codecs. Real unchanged XTS/XLD plus mixed literal, variable-length, arbitrary ordering/collision, tamper, stale-proof controls remain mandatory before actual executable implementation. No production qualification or performance claim.
