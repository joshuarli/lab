# LAB-55: Compose the bytes literal family into the XSH lexer
Status: running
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
Pending.
