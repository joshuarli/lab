# LAB-62: Is successful payload discard already a deterministic author repair?
Status: completed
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
All six actual exposed checker replays reproduce the three historical
diagnostics; current structured let _ = insertion exactly corresponds to
two existing accepted whole files and the third specific accepted line.
No reconstructed author source or execution. Eighteen checker and twenty
normal/forced owned runtime arms preserve explicit successful payload
discard, raw Result/data failure distinction, Unit propagation,
guard/copy/Bool and final integer exit semantics. Reject new syntax:
existing structured diagnostic already addresses this observed repair
barrier; await fresh Luna evidence instead. No issue or production
change. [Exact receipt](../../lab/evidence/refresh/2026-12-27-lab62-value-discard.md).
