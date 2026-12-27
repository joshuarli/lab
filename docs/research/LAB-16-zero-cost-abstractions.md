# LAB-16: Can native eager reductions erase materialized comprehensions without changing fault order?
Status: running
Priority: P0
Effort: M

## Summary
After LAB-7's interpreter fusion result was parked, explore native sink-specific deforestation on actual XLD and XTS eager list comprehensions. The first targets are `len()` and `is_empty()` consumers of temporary typed comprehensions, retaining eager traversal. Receiving owner: XSH native compiler.

## Motivation
XLD `linker.assemble.join` counts local symbols with a temporary nested filter comprehension and `.len()`. XTS `parser.duplicate_members` computes conflict using `![kind for kind in prior if kind != …].is_empty()`. These real programs can expose temporary allocation and callback abstraction cost independent of a representation change. A short-circuit rewrite is not generally equivalent: later checks can fault.

## Design
- **Hypothesis:** a native sink-specialized emitter can retain the exact eager order while removing the temporary list for a projection/filter count or emptiness result. Reject if any projection/order/fault differs, allocation savings are absent or the native gate is unsupportable.
- **Scope:** existing native emitter only; no lazy/eager semantic changes, no interpreter fusion resurrection, no manual changes to production consumer source. Specialize only a nonescaping temporary whose sink is known. Separately measure from LAB-15 and LAB-14.
- **Method, pins, scope, oracles:** [registered experiment](../../lab/evidence/refresh/2026-12-27-lab16-zero-cost-abstractions.md). Real source expressions, exact typed contracts, source-bound compiled slice and interpreter oracle. Report refusal when surrounding real functions cannot be emitted.
- **Budget/decision:** bounded CPU only, one shared link if approved; zero deviations and measured source-bound allocation removal to recommend follow-up. No speculative production merge.

## Alternatives considered
Short-circuit `any` is only legal after proving all later effects/errors absent; scalarizing entire interpreter pipelines repeats LAB-7's complexity/regressions. Target native scalar sink first and preserve existing `poll` checkpoints.

## Open questions
Actual native coverage of nested comprehensions and enum/pattern surrounding functions may limit the experiment. Full XLD product input corpus unavailable locally; current XTS complete parser baseline requires shared native qualification.

## Decision
Pending registered experiment.
