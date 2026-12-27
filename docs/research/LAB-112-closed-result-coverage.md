# LAB-112: Closed-family Result value coverage experimental RFC
Status: completed
Priority: P0
Effort: M

## Summary
LAB-105 recommends P2 only. Prepare a small detached experimental checker
patch and exact larger-host qualification packet. No product branch,
compiler build, runtime test, model call or language promotion here.

## Design
[Registration](../../lab/evidence/refresh/2026-12-27-lab112-closed-result-coverage.md).
Reuse existing syntax and checked nominal/error metadata. Do not modify
generic exhaustiveness, union patterns, inference, ordinary statement
coverage, or error handling. Conservatively retain the existing proof
when family/variant identity or payload irrefutability is uncertain.
P4 remains held.

## Decision
Detached source patch applies exactly to pinned current XSH preimages;
all four source/guide/caller diffs and exact postimages independently
verified and reproducible. Frozen 24 previous +10 prospective checker
controls, direct-tail and expression runtime golden, canonical alias
collision refusal and actual Full cold/warm gate for larger host.
Three exact XSQLite source-only caller rewrites each subtract two lines.
Current guide correction and conditional candidate guide are separate
template+generated patch stages. Neither P2 source nor new fixture
compiled or executed. No production change; hold all promotion until
the actual owner qualifies the candidate. P4 remains held. See exact
[receipt](../../lab/evidence/refresh/2026-12-27-lab112-closed-result-coverage.md).
