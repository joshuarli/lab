# LAB-202: Do direct literal prefix guards remove material remaining lexer allocation?
Status: completed
Priority: P3 (assumed)
Effort: M

## Summary
Determine whether the already-read source byte can reject impossible direct
b/p/g literal prefix checks without changing bounded common compiler behavior.
The receiving project is the Lab convergence model only.

## Motivation
LAB201 qualified fixed_at but left these three direct branches untouched.
The independent current residual screen attributes 22.03/32.49/33.99% of
separate whole allocation to the three nonnested callsites and proves at least
66.2% of calls are impossible from mutually exclusive leading bytes. This
is a measured region ceiling, not a forecast. New actual matched ABBA needed.

## Design
[Prospective exact frozen registration](../../experiments/singularity/lab202-direct-literal-guards/PREREG.md).
Use only three conditions with existing cached byte, same prefix check on
survivors, unchanged downstream decoding/ordering. Freeze actual source,
independent UTF8/offset/literal/refusal oracle, current pinned runtime and
previous accepted exact whole Program/fuel fixtures. Actual both arms and
routes, fresh matched ABBA whole bytes, ≥10% each WC10/Count32, peak≤5%,
A/A≤2%, secondary no worse than 1%; all historical, donor and bounded
interruption gates. 1.5GiB per child, <=250MiB disk, no host/model spend,
no runtime/compiler product changes, not a new lexer. Negative stops.

## Alternatives considered
Revisit fixed_at, quote_at or prefix iterator: already qualified, not new
factor. Parser token classification and keyword table: actual whole
parser region <10%, isolated repeats smaller. Stage1 schema/pipeline:
owner reserved. A new table or source-specific shortcut is out of scope.

## Open questions
None for exact frozen scoped Lab experiment. Broader native/product adoption
and cross-stage cumulative same-work accounting remain separate decisions.

## Decision
Adopt exact three direct leading-byte guards in Lab common lexer only.
[Actual results](../../experiments/singularity/lab202-direct-literal-guards/RESULTS.md):
matched Stage1-composed whole allocated bytes decrease21.52/31.26/33.37%
WC10/Count32/schema35 with all conservative peak/noise gates; independent
semantic/cost/final audits pass, including all historical both outer routes
and Stage1 current exact holds. No CPU/wall/RSS/native/production claim.
Reopen for any relevant source identity or semantic contract change.
