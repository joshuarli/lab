# LAB-40: Compose valid ordinary escaped string literals into the XSH lexer
Status: completed
Priority: P1
Effort: M

## Summary
Extend [LAB-33](LAB-33-raw-quotes.md) with actual plain, single-delimiter,
non-interpolating string lexical scanning, supported escape decoding
(including UTF-8 byte/Unicode escapes) and exact ordinary unterminated
string lexical diagnostic. Independently compare complete actual
Rust/Lean corpus token spans/lexemes and, only where exposed, parser
literal-record text. Explicitly refuse ordinary block/triple strings,
interpolation and invalid escapes/invalid decoded UTF-8. Preserve raw and
flat paths. No full parser/formatted/byte/path/glob literal or native claim.

## Design
Source actual Rust `syntax/literal.rs:526 escape_end`, lexer
`decode_escape`, parser `decoded_quoted_text` and official independent
Lean lexical/literal corpus. [Frozen experiment](../../lab/evidence/refresh/2026-12-27-lab40-escaped-strings.md)
pins source/artifact/tool, reuses exact prior Buffer projection and
composed scanner, freezes independent eligibility, derived controls,
exact pass/fail and two separate mutations. No model/compilation/link,
production edits or full bootstrap. Ordinary valid escapes can be a
real component once independent qualification holds; parser-level
block layout/interpolation/semantic diagnostics remain separate.

## Alternatives considered
Port all quote types and parser (too broad), only trivial ASCII escapes
(not representative), or plain single-delimiter non-interpolating strings
including supported UTF-8 escapes and independent decoded-value oracle
(this screen). Raw triple lexing remains previous qualified subset.

## Decision
**Refine (narrow component only).** The exact actual source-start candidate
matched 22,617 admitted rows, 57,755 token records, 225 diagnostics,
1,164 independent decoded text records, and refused 2,431 rows without
partial output. Both preregistered negative mutants detected the intended
error. Exact prior full-source and derived identities preserved. High-byte
hex had two actual distinct positive spellings, not eight, and no raw-dollar
coverage. This is not full lexer/parser coverage, native qualification or
production approval. See the immutable evidence and replay above.
