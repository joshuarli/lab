# LAB-79: Can direct symbol columns survive actual global resolution?
Status: registered
Priority: P0
Effort: M

## Question
LAB72's direct producer improved real retention at the parser and selection
query. Does preserving the exact columns through the actual ordered
global resolver and duplicate diagnostics keep the observed benefit, or
does full-row escape erase it? Use the same actual 64-object cohort, not a
new synthetic throughput test.

## Design
[Registered experiment](../../lab/evidence/refresh/2026-12-27-lab79-xld-column-resolution.md).
Four separate arms, original boxed parser/resolver, direct parser then
restore before resolver, direct parser and projected column resolver, and
direct projected resolver followed by full plan restoration. Real
strict/allow-multiple and duplicate behavior, actual ordered diagnostics,
full typed resolution equality and separate public compatibility adapter.
Compare only actual retained process counters and allocation stats;
no compiler, native, whole link or speed claim.

## Decision
Pending.
