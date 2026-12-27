# LAB-50: Does inferred mutability remove a meaningful authoring barrier?
Status: running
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
Pending.
