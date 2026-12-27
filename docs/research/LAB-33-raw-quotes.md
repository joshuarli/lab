# LAB-33: Compose raw quoted literals into the XSH flat lexer
Status: running
Priority: P1
Effort: M

## Summary
Extend the independently qualified [LAB-27](LAB-27-flat-lexer.md) source-start
subset with the actual raw quote family: r"..." text, rx"..." regex and
e"..." environment spellings, single and triple delimiters, raw bytes
provenance, and unterminated raw string lexical diagnostics. Also qualify
derived UTF-8 comment positive controls from existing official lexer data.
No parser value decoding, semantic environment-name/regex parsing, ordinary
escaped strings, interpolation or native/production self-hosting claim.

## Design
Actual Rust `syntax/literal.rs:74 scan_quoted_literal` and
`syntax/lexer.rs:748 lex_string` define these raw branches. Lean
`Lexer.lean:383 scanQuoted` and `lexQuoted` remain independent. Reuse
exact flat/numeric source from LAB-27, add one raw quote subroutine before
the existing unsupported quote refusal. [Frozen experiment](../../lab/evidence/refresh/2026-12-27-lab33-raw-quotes.md)
pins artifact/source, independent byte eligibility, derived controls,
exact acceptance and two negative cases. Use actual published static
Crabc4201 interpreter, no native/compiler work or production edits.

## Alternatives considered
Full escaped/interpolated lexer (too wide); synthetic raw strings only (no
whole-source integration); actual raw family plus independently admitted
whole official corpus subset and derived diagnostic/UTF-8 slices. The last
is a genuine incremental frontend component without reopening the roadmap.

## Open questions
Can raw quote scanning preserve source start discovery and exact oracle
boundaries even when raw delimiter/newline/UTF-8 interact? Full quoted
literal decoding, nested interpolation, parser and native qualification
remain separate and held.

## Decision
Pending.
