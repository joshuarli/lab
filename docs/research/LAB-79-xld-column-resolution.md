# LAB-79: Can direct symbol columns survive actual global resolution?
Status: completed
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
**Refine sustained representation; reject treating a producer-only adapter as a product win.** Real 64-object global resolver, 2,830 sites, full typed parity, 333+333 actual restored-row API gates. E versus original A -30.20% incremental PSS/private, -10.46% tracked peak, -4.70% events/-1.16% requested bytes; late F escape +31.35% incremental PSS/private and +14.23% tracked peak versus A. No native, automatic, whole-link or throughput claim.
