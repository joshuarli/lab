# LAB-105: Can direct nominal error patterns express the existing exhaustive match?
Status: completed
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
Recommend narrowly scoped P2 value-match coverage RFC only. The pinned
Xsqlite source has 18 production and 22 test lexical first-arm
singleton-family candidates, three individually inspected; 24 corrected
actual checker controls and two exact existing runtime routes plus
independent finite model qualify the current boundary. Retain existing
nested idiom until an actual candidate qualifies. Hold P4 without real
closed-union demand and canonical family+variant resolution; unqualified
coverage is demonstrably unsafe in the model. No production change,
new syntax, statement coverage, Error widening or throughput claim.
The [receipt](../../lab/evidence/refresh/2026-12-27-lab105-nominal-error-patterns.md)
records all original/corrected fixtures, statuses, diagnostic spans,
source census, model and exact runtime outputs.
