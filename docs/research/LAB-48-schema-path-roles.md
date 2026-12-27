# LAB-48: Decode remaining source identity and canonical-default roles in real prepared images
Status: running
Priority: P1 (assumed)
Effort: M

## Summary
Finish the typed audit started in LAB36/LAB41 on the same immutable actual XTS/XLD whole-entry images. Decode exact variable-middle fields through schema maps, and typed error-expression payloads to resolve the five remaining XLD pooled names; prove field roles independently or leave unknown. Nominal family tags may occur within canonical default strings alongside literal data.

## Motivation
LAB41 typed24 XTS /122 XLD previously unknown string-pool occurrences, five XLD pool rows held,15 outside held, and actual mixed literal/metadata collision. Prior244/305 length-prefixed source-like strings still descriptive. Exact4201 source SchemaIdentity.module, SchemaContent.defaults, canonical_defaults and LoweredErrorExpr::Structured give concrete next candidate roles, but text resemblance alone is not evidence.

## Design
- Read-only exact images and original decoder anchors. Explicit bounded variable-middle decoder of source-defined wire order, no native layout guesses, checked options/enum tags/lengths/map key uniqueness. Trace SchemaIdentity.module and recursively canonical-default token role and offsets. Match both endpoints to actual prior independently verified pool start, report complete only if all sections decoded and checked. If unsupported stop and preserve verified subset.
- Decode ExprError106 Structured actual payload family/family_identity/variant, field/facet bounds and one-based references against actual structural strings; only count typed roles. Independent current published-product nominal/error/literal collision fixture and synthetic bounds/token controls. Frozen [protocol](../../lab/evidence/refresh/2026-12-27-lab48-schema-path-roles.md).
- No core build, artifact modifications or loading changed bytes, no current proof reuse, no production code or performance claim. Unknown fields remain implementation hold.

## Alternatives considered
Disallow string prefix rewriting, claiming canonical family identity from spelling, arbitrary offsets, partial map accepted as whole, or treating source labels as canonical paths. A narrowly verified subset and precise blockers remain valuable.

## Open questions
Whether exact variable-middle wire decode reaches independently anchored string pool; whether all 15 outside positions are tagged canonical default semantics; whether all five pooled unknowns have verified error expression roles, and actual literal collisions.

## Decision
Pending.
