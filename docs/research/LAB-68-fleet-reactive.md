# LAB-68: Typed reactive fleet list with exact independent patch oracle
Status: running
Priority: P1
Effort: M

## Summary
Source-grounded architecture pilot beyond LAB43: current Stats FleetPage
filters, places guests/away hosts, sorts and paginates, renders keyed
rows and retains same-query refresh data on failure. Test whether an
XSH typed reactive stage cache and keyed logical patch model can avoid
expensive recomputation without stale dependencies, order, identity, or
escaping bugs. No browser or actual frontend substitution.

## Design
[Registration](../../lab/evidence/refresh/2026-12-27-lab68-fleet-reactive.md)
freezes exact consumer source, authored states and independent full
projection, typed XSH processor, independent patch interpreter and
mutants. Count recomputations and key work, not CPU improvement.
No service/browser, model, held-out work, production changes or new
language syntax.

## Decision
Pending.
