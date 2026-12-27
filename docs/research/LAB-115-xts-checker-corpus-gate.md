# LAB-115: Genuine retained checker project admission
Status: held
Priority: P0
Effort: M

## Question
Does the existing qualified XTS checker fixture contain a substantial
retained AST/symbol/declaration collection, sufficient to justify an
independent representation architecture experiment after LAB108 rejected
a manufactured token table?

## Design
[Preregistered qualification screen](../../lab/evidence/refresh/2026-12-27-lab115-xts-checker-corpus-gate.md).
Exact original XTS and XSH pin plus Microsoft 7.1.2 artifact SHA,
existing donor checker harness including exact adverse controls; do not
substitute historical emit-only corpus or construct synthetic input.
No product writes, native/core build or new network corpus fetch.

## Decision
Reject candidate admission at exact artifact checksum gate: pinned archive SHA matched, both direct member and extracted executable SHA f76823e3…176f disagree with required 0adaee78…2502. No binary or checker/census/profile execution. Source owner must reconcile immutable artifact pins and rerun original native oracle controls before any checker-layout investigation.
