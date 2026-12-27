# LAB-112: Closed-family Result value coverage experimental RFC
Status: active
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
Pending source applicability and handoff. Actual compilation, test and
production decision belong to an authorized isolated larger-host owner.
