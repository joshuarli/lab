# LAB-45: Private nominal types and provenance at module boundaries
Status: completed
Priority: P1
Effort: S

## Summary
Follow LAB43's demonstrated nominal type identity versus escaped-content
property. Determine whether private construction plus exported factory
and serializer prevents accidental forgery across real XSH module
boundaries, including dynamic and contextual conversion paths. Compare
built-in validated types. Avoid treating intended documented behavior as
a compiler bug or proposing general opaque types without evidence.

## Design
[Registration](../../lab/evidence/refresh/2026-12-27-lab45-private-provenance.md)
fixes current source, real fleet use inspection and isolated checker /
normal/forced interpreter controls. No real consumer execution, browser,
live paths, external calls, model/author code or production changes.

## Decision
Private names, nominal identity and immutability reject seven ordinary
construction/mutation mistakes. Five actual routes still establish the
private category from raw shape (contextual require, dynamic call,
exported alias constructor/require, nested wrapper require). Seventeen
checker controls and twenty normal/forced runtime arms confirm identical
behavior, including genuine RelPath lexical validation and malformed
nominal dynamic rejection. Do not treat these documented conversions
as bugs. Prefer existing typed raw-input escaping at the serialization
boundary for LAB43; no new grammar or product change. See the
[exact receipt](../../lab/evidence/refresh/2026-12-27-lab45-private-provenance.md).
