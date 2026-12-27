# LAB-55: Compose the bytes literal family into the XSH lexer
Status: completed
Priority: P1
Effort: M

## Summary
Extend LAB-47 with the actual b-prefixed byte literal family, both
single- and triple-delimiter, preserving non-UTF8 byte sequences,
literal dollars and triple content without string margin normalization.
No raw byte prefix exists in the pinned grammar. Compare full lexical
tag/span/lexemes and exact independent parser bytes, refuse invalid
escapes and unsupported contextual quote families without partial
output.

## Design
[Pre-registration and source pins](../../lab/evidence/refresh/2026-12-27-lab55-byte-literals.md).
Separate lexer's strict byte escape rules from parser literal record
decoder: the latter would permit escaped dollar in isolation, but the
lexer rejects. Never convert decoded arbitrary bytes to text. No
source-program execution, model or compiler build, product change or
full frontend claim.

## Decision
**Refine this narrow component.** Exact 25,248 selected rows, 23,272
admitted, 1,976 explicit refusals, 59,599 token records, 251 lexical
diagnostics, 1,534 independent text and 275 byte-array values (1,340
bytes, 28 nonUTF8 arrays, 11 triples); all exact. Both actual mutants
expose intended errors (28 false refusals and 3 wrong admissions).
All prior 24,918 full and 226 derived identities preserved. Triple
unterminated positive absent; no raw byte prefix in grammar. No full
frontend/native or production approval. Exact evidence linked above.
