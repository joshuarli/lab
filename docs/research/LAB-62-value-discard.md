# LAB-62: Is successful payload discard already a deterministic author repair?
Status: running
Priority: P0
Effort: S

## Summary
Three actual exposed older Luna programs propagate a fallible non-Unit
operation but omit explicit discard of the success payload. Two accepted
counterparts differ by exactly the proposed insertion; determine whether
the current structured checker diagnostic already solves this author
barrier and whether changing statement semantics would lose intent.
Distinct from nested Result error capture or general typed failure sets.
No production syntax change or author execution.

## Design
[Registration](../../lab/evidence/refresh/2026-12-27-lab62-value-discard.md)
freezes all three exact pairs, one current XLD callsite, source and
handwritten success/failure/Unit/copy/guard/terminal/builtin checker
controls. No auto-applied author fix, actual consumer execution,
model, sealed data, compiler build or product change.

## Decision
Pending.
