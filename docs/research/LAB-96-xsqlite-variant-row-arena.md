# LAB-96: Can a typed variant arena retain actual XSQLite result rows?
Status: completed
Priority: P0
Effort: M

## Question
XLD exact homogeneous symbol collections had source-layout savings. XSQLite
uses heterogeneous SqlNull/SqlInt/SqlReal/SqlText/SqlBlob values in nested
rows with optional rowid. Can a tagged column/arena preserve full raw
typed row semantics and lower actual retained costs while feeding existing
ordering operators, without assuming homogeneity or altering the engine?

## Design
[Registered experiment](../../lab/evidence/refresh/2026-12-27-lab96-xsqlite-variant-row-arena.md).
Exact checked-in owned SQLite reference shapes fixture, actual XSQLite
catalog scan of both complete tables, full typed roundtrip and actual
unmodified sort consumer compared to original index/reference ordering.
A boxed rows, B exact variant arena and projected consumer cells;
explicit unknown/ragged boxed fallback. Measure paired actual retained
RSS/PSS/private and allocator traffic/peak, no C6 engine tuning,
automatic/native/whole-engine speed claim.

## Decision
**Hold/reject adoption on this mixed row workload.** Exact 7,637 actual rows/26,548 typed cells, original SQLite walk 25,457 entries and original sorted/index parity, full error and alias controls. Tracked peak -7.56% but allocation bytes +3.39% and initial retained RSS -1.89%; separately preregistered post-catalog fence remains negative/noisy, absolute retained ranges overlap (-0.33% median). No meaningful retained percentage gate. Preserve source counterexample and no further engine/source tuning.
