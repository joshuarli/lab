# LAB-41: Identify the actual typed roles of remaining checkout path bytes in prepared images
Status: running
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
Pending.
