# LAB-34: Which cold preparation phases own XSH allocation traffic?
Status: planned
Priority: P1
Effort: M

## Question
LAB29 verified a current XSQLite replay, but its published XSH predates per-phase allocation accounting and its bounded profile was incomplete. LAB28 already has exact cold stats for current XTS help and XLD version workloads. Determine whether checking/solving/fact publication, compact declaration publication, or lowering/verification/installation owns actual allocation requests and requested bytes; do not infer allocation location from CPU time or aggregate peak. Choose only a later measured allocation hotspot, not speculative representation changes.

## Existing delivery
Exact current XSH master 3aa4dcb9692136f1fd0b3797653a0c4a6fd69639 includes 6bf8f5ac118f041209eabcbf2376f9fbd62dcbd4 (feat(runtime-stats): charge allocation requests to preparation phases). No duplicate instrumentation or core build. Published release 4201fdd5ccafb958839a81aa25558a671ed31d9c lacks allocation-by-phase. Await and verify exact release 3aa4dcb9692136f1fd0b3797653a0c4a6fd69639 (workflow 52048709048). No substitute host build or consumer repin. Generic XSH observation only; no XSQLite C6 tuning, performance benchmarks, production changes, or native compiler ownership overlap.

## Execution
[Prospective gate and source audit](../../lab/evidence/refresh/2026-12-27-lab34-preparation-allocation-attribution.md). [Report validator](../../lab/lab34-preparation-allocation-attribution/validate-phase-stats.jq). Reuse actual LAB28 historical cold receipts for baseline shape and negative missing-field test, then exactly two fresh cold runtime-stats invocations per fixed real consumer source and verified new published artifact. Validate status/output bytes against old exact oracle, total count/bytes identity, phase observation admission, strict numerical bounds; any failure is inconclusive, never bypass. A/A repeatability; no speed, peak-per-phase, physical retention, or hot function claims.

## Acceptance
Two matched reports per actual consumer, exact output and positive phases conserving construction total; if count or bytes differ across arms >1% per relevant phase, no stable allocation ranking. A phase accounting for >50% requested bytes (or requests separately) on both successful A/A arms qualifies for subsequent finer instrumentation, not a proven individual hot allocation site. If no verified release or no clear majority, defer. Source audit identifies allocation-producing operations and phase boundary caveats, not measured hotness.
