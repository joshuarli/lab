# LAB-194: Can the common compiler execute a complete unchanged wide-integer helper family?
Status: accepted
Priority: P1 (assumed)
Effort: M

## Summary
Expand LAB-118 toward useful unchanged source coverage by selecting one
closed real helper family, not an additional synthetic microbenchmark or
alternate compiler. Complete the seven unsigned-wide helpers from shuf
after LAB-186 qualification, with independent reference and old corpus
gates.

## Motivation
The canonical compiler executes isolated WC and wide arithmetic routines
and named Count schemas, but not the full unsigned-wide helper family.
The owned census in [RESULTS.md](../../lab/lab194-wide-library/RESULTS.md) demonstrates 18/35 exact admitted cases
and 17 refusals, including the complete group. The narrower remaining
frontier is typed optional values and text methods/operations, not a
whole new runtime representation.

## Design
See [PREREG.md](../../lab/lab194-wide-library/PREREG.md) and [RESULTS.md](../../lab/lab194-wide-library/RESULTS.md) for exact source and binary revisions,
frozen independent oracle, actual baseline, acceptance gates, scope,
budget and disproof. The 34 ordinary whole-family wrappers and four
false observer controls are prospective to implementation and
already independently checked on the pinned production product.
No production edits or shared compiler writes before LAB-186 integration.

## Alternatives considered
WC decode and TR Run/Count helper closures each had one actual positive
production witness and canonical refusal; they require further source
surface beyond the selected shuf family. Prior WC width and Count.add
studies remain intact.

## Open questions
Post-LAB186 baseline exact source identity and remaining frontier;
the complete candidate is not implemented; independent old and new
qualification pending. Source changes owned by the common compiler writer.

## Decision
Accept this specific extension target. No candidate adoption,
performance or complete XSH claim. Reopen selection if LAB-186 or later
qualified common source substantively changes the measured frontier.

Independent recovery review: [evidence receipt](../../lab/evidence/refresh/2026-12-27-lab194-wide-library.md).
