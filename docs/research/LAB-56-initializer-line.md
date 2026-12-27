# LAB-56: Is newline after a mandatory initializer separator worth accepting?
Status: completed
Priority: P0
Effort: S

## Summary
The current Luna pre5 aggregate identifies multiline initializer starts
after = as a joint leading failure (three rejected first programs).
The individual pre5 programs are not in the exposed committed corpus;
use the only prior exposed Luna source pair matching this exact shape
and bounded handwritten grammar controls. Distinguish a truly safe
syntax reduction from a useful diagnostic for the existing same-line or
grouped expression idiom. No parser implementation or author execution.

## Design
[Registration](../../lab/evidence/refresh/2026-12-27-lab56-initializer-line.md)
pins the actual source and aggregate, real fleet caller, checker
replays, own exact runtime outcomes and potentially swallowed following
statement controls. No raw/sealed reconstruction, model calls,
real consumer execution, program rewrite, compiler build, product changes.

## Decision
Two exact exposed checker replays and 22 owned checks/14 normal-forced
runtime arms establish the incumbent rule. The pre5 report is aggregate
only; the one actual older Luna pair entails other simultaneous errors
and is not a whitespace-only repair witness. Existing same-line and
grouped formatting preserve the tested typed/effectful semantics.
Blind joining can bind an intended independent result-bearing call,
while current malformed statements are rejected. Hold grammar change;
prefer existing formatting and possibly targeted explanation if fresh
Luna evidence justifies it. No issue or production patch. Exact
[receipt](../../lab/evidence/refresh/2026-12-27-lab56-initializer-line.md).
