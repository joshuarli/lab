# LAB-76: Typed event-driven fleet dependency invalidation
Status: completed
Priority: P1
Effort: M

Question: Can a persistent typed host index and explicit field/topology
signals eliminate LAB68's repeated whole dependency-key rebuild, without
assuming a streaming delta API, stale publication, broken logical identity,
or inaccurate dependency closure? Use the actual Stats source and the
previous independent full semantic oracle; no product or browser work.

[Registration and receipt](../../lab/evidence/refresh/2026-12-27-lab76-event-invalidation.md).

## Decision
Both candidate arms pass previous 35 and new 109 event independent
full, patch and retained-identity gates in default/forced execution;
five mutants each rejected in each route. Simple typed invalidation
eliminates 50,810 projected dependency key items and lowers index
updates to 313 vs 11,492 rebuild entries on large; necessary snapshot
reads, field reconciliation and residual patch scans remain. Root
membership avoids eight conservative guest-only sort/page passes
but increases summed logical operation proxy, so do not adopt that
specialization unconditionally. No timing, allocation/browser or
actual Stats equivalence claim. Keep this as isolated library
architecture evidence; next is actual scoped component qualification.
