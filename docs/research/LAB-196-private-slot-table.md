# LAB-196: Is a private indexed slot table a material XLD ownership/fusion target?

Status: completed
Priority: P2 (assumed)
Effort: S

## Summary

Determine whether the actual unchanged XLD fill_table's fresh private
dense list and repeated indexed stores are a worthwhile independent
representation target. No source change or alternative implementation
until an actual bounded baseline places material traffic outside its
direct hash calls.

## Motivation

The historical XLD map replacement worsened full link allocation
bytes by 1.4%, and prior interpreter liveness studies did not identify
profitable nonescaping production-shaped writes. Current main has
private slots with no visible alias before return. These are source
hypotheses only. The matching full musl link object closure is
unavailable, and current owner fixes already address field-list sharing
and accepted-type cache collisions; don't duplicate those.

## Design

See SCREEN.md (frozen locally before target execution) and RESULTS.md
for exact runtime/source identities, actual reduced object groups,
independent full table oracle, disproof and caps. Compare profile
inclusive/direct child allocation requests with observed same-pair
unprofiled root A/A as a bounded materiality screen. No speed claim and
no full-link substitution.

## Alternatives considered

A dense map-based slot replacement failed historically. An optimizer
for all mutable aggregates lacks evidence; a source-specific hash
rewrite overlaps previous owner work. Keep exact existing code.

## Open questions

The actual current full XLD musl fixture remains unavailable on this
cloud. Nonhash slot-write share may be re-screened only if a new full
fixture profile establishes materiality.

## Decision

Reject this reduced-screen mechanism as a next optimization target.
The nonhash residual traffic (447,538 B and 194 requests, including
required output storage) is below the preset 5% root threshold in both
metrics. All real source outputs match independent table oracle.
No production, general ownership, full-link or time conclusion.

[Experiment and independent review](../../lab/evidence/refresh/2026-12-27-lab196-private-slot-table.md).
