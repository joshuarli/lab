# LAB-41: Identify the actual typed roles of remaining checkout path bytes in prepared images
Status: completed
Priority: P1 (assumed)
Effort: M

## Summary
Follow LAB-36's actual wire census (24 unknown XTS, 142 unknown XLD occurrences). Independently map typed sections, string pool ranges and references against exact wire format. Separate confirmed role references from inferred/path-looking strings. Determine whether typed relocation design has a concrete finite implementation seam for whole-entry reuse.

## Motivation
LAB-36 documented 268/447 body root-prefix offsets and 244/305 immediate length-prefixed known source strings; 24/142 not classified. Exact old XSHIMG08 whole-entry and current unchanged codec (source refs in LAB36) contain RawFullRows vectors, including a pooled string_bytes stream with IrRange descriptors. FullBuilder.intern_string shares equal strings between path metadata and ordinary language data. A path rewrite based on value spellings is wrong even if prior corpus bytes align.

## Design
- Read-only bounded independent decoder of exact actual prior A/B images; verify exact file SHA and artifact format, no payload writes, no application.
- Decode prefix typed pools in source order, locate candidate strings/string_bytes and adjacent bytes/byte_data by unique structural invariant and validate against typed row references; if section location not provable, label unknown. Explicitly count confirmed reference roles (driver Use key, driver program/binding owner; ordinary literal expression/value; additional roles only where exact codec inspected), not guess from nearby bytes. If full typed decoding infeasible classify partial.
- Exact contained actual literal/dependency key collision controls on published Crabc4201, independent same-source byte output and current A/B diagnostics, inspect if string pool IDs coalesce; malformed/truncated/model bounds controls. Exact frozen [protocol](../../lab/evidence/refresh/2026-12-27-lab41-path-codec-census.md).
- No compiler, no candidate or production path, no proof reuse. Separate conclusions for path-bearing pool locations and verified role of references; unknown remains blocker for safe whole-entry relocation.

## Alternatives considered
Blind substring replacing, arbitrary binary rewrite, treating every absolute-path-like string as metadata, guessing struct alignment from bytes or relying on proof equivalence are rejected. A source-verified independent finite map is useful even if partial.

## Open questions
Which of previously unknown body offsets can be proven string-pool rows and what typed roles reference them? Where does a literal collide with a structural identity? No compiler proof.

## Decision
**REFINE / implementation HOLD.** Exact four immutable LAB28 images inspected with independently corrected one-based typed prefix/structural pool decoder. All24 previously unknown XTS and122 of142 XLD body occurrences on verified distinct source-label pool rows with typed DriverUse.key/driver program owner/binding identity owner/function metadata owner references. A/B normalized records exact. XLD5 structural-only pool rows and15 outside pool remain unknown, no exclusivity claim. Previous244/305 length-prefixed source-like occurrences not classified as typed fields by this experiment. Actual independent decoder failures preserved, source-corrected ID mapping,15 synthetic controls and8 actual memory truncation controls refused. 

Actual absolute-entry collision 6/6: same source bytes both trees. A string pool ID1 (raw2) is read as ordinary ExprStr literal and source-bound key/driver/function owner; B metadata uses new B physical path at ID1 and unchanged A literal at ID6. Program prints A literal and actual current defining origin, not stale path. Relative-entry fixture A output correct but independent decoder refused canonical key vs relative source label; retain as negative scope proof, not product issue.

This independently requires typed role split before image interning/canonicalization or deny mixed role; not generalized path rewrite. Remaining unknown fields, source graph and fresh verifier/activation checks plus real top-level consumer qualification still required per LAB36. Evidence and controllers [here](../../lab/evidence/refresh/2026-12-27-lab41-path-codec-census.md). No portable candidate, compiler build, production change, prior proof reuse or performance claim.