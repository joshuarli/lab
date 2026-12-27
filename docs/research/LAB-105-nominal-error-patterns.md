# LAB-105: Can direct nominal error patterns express the existing exhaustive match?
Status: active
Priority: P0
Effort: M

## Summary
Resolve LAB-13 P2/P4 independently of inference or statement coverage.
Compare a narrow checked, value-position Result pattern rule with the
existing nested family match. A union must use canonical nominal identity,
not a variant's spelling. Receiving project XSH; no implementation.

## Motivation
LAB-32 already qualifies the nested match for real XLD callers. Current
Xsqlite repeatedly nests an exact singleton StatementFailure/DmlFailure
match solely to select its payload, a genuine source burden that P2 could
remove. P4 needs distinct evidence: shared error names across modules
cannot identify the family, and broad Error cannot become closed.

## Design
See the frozen [registration](../../lab/evidence/refresh/2026-12-27-lab105-nominal-error-patterns.md).
Pinned current source and exact released checker, owned synthetic typed
controls, independent bounded pattern-state model, default/forced existing
nested runtime. No compiled product candidate, author/model execution,
sealed material, fleet consumer execution, or language change. Reject a
general subtraction if the existing contract is required.

## Decision
Pending.
