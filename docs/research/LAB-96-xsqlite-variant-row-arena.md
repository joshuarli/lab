# LAB-96: Can a typed variant arena retain actual XSQLite result rows?
Status: registered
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
Pending.
