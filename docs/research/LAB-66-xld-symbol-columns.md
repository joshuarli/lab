# LAB-66: Can homogeneous symbol columns preserve complete XLD Objects and lower retained cost?
Status: registered
Priority: P0
Effort: M

## Question
LAB14's row-packed relocation mirror is not a symbol column layout. Can a
single immutable exact-shape symbol-table storage plan group scalar fields into
homogeneous columns while retaining variable-size/variant values separately,
without per-row reconstruction on an actual definition-name traversal?

## Design
[Preregistered experiment](../../lab/evidence/refresh/2026-12-27-lab66-xld-symbol-columns.md).
Use the original XLD parser and actual 64-object corpus, with a separately
typed experimental representation of the complete object (symbol-free
Object shell plus exact columns). Keep all objects live, preserve complete
roundtrip equality and compare the actual XLD selection rank/name semantics
without row materialization. Measure observed fresh-process retained-stage
RSS/PSS/private bytes and runtime allocator traffic separately; source-level
conversion and projection are included. This is not actual compiler
inference, full link, or production layout. No other LAB interventions.

## Decision
Pending.
