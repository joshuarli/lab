# LAB-82: Matched reactive architecture allocation observation
Status: completed
Priority: P1
Effort: M

Question: Does the isolated LAB76 event-driven graph's counted work
reduction correspond to fewer actual XSH runtime allocation requests
and requested bytes than exact LAB68 projected-key caching? Measure
separate retained-trace and compact-only observer policies using
unchanged core function text and both already-qualified datasets.
Root-membership specialization included as distinct comparison.

[Registration and evidence](../../lab/evidence/refresh/2026-12-27-lab82-reactive-allocations.md).

## Decision
Actual published XSH execution allocations reduce reproducibly on
both datasets and both matched observer policies. Large compact
simple 45.6% fewer requested bytes; more precise root-scoped another
3.5% lower execution bytes, despite coarse LAB76 work proxy.
Corresponding cold aggregate byte totals favor simple on large
(17.7% lower vs baseline); small cold allocation total grows 42.7%.
Root-map effect workload-dependent. No time, actual product/browser
or physical heap claims, no production change; use actual scoped
component and prepared-runtime economics to settle adoption.
