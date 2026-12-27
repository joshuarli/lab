# LAB-50: Does inferred mutability remove a meaningful authoring barrier?
Status: completed
Priority: P0
Effort: S

## Summary
The exposed mistake corpus contains a large check.assign-let cluster.
Evaluate whether the explicit distinction between immutable let and
mutable var is removable, or whether a local declaration diagnostic
could address author slips without changing binding semantics. Respect
capture, type inference, effects, snapshots and scope. No production
compiler patch.

## Design
[Registration](../../lab/evidence/refresh/2026-12-27-lab50-mutable-binding.md)
fixes all 40 exposed pairs selected by the historical code, real fleet
source use, and hand-written isolated checker/runtime controls. No
author or consumer execution, automated repair application, model,
sealed data, compiler build or mutation of product source.

## Decision
Reject broad mutability subtraction. Eighty exact exposed checks
reproduce 231 assign-let diagnostics, strongly concentrated in one
historical author stratum; 144/147 program+target-name groups have a
unique simple textual let candidate, not a proved binder repair.
Eighteen owned checker and sixteen normal/forced runtime controls confirm
the explicit distinction, particularly immutable generic callable alias
versus monomorphic mutable slot, purity/parallel boundaries, scope,
copy/snapshot and compound sequencing. A narrow actual misleading
binder diagnostic and missing declaration location merits
[XSH #1716](https://github.com/laputa-systems/xsh/issues/1716), unclaimed.
No production patch, machine repair or broad language change.
See the [receipt](../../lab/evidence/refresh/2026-12-27-lab50-mutable-binding.md).
