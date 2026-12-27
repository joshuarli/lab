# LAB-27: Compose a boundary-discovering flat XSH lexer subset
Status: running
Priority: P1
Effort: M

## Summary
Move from [LAB-24](LAB-24-numeric-lexer.md)'s oracle-start numeric
subroutine to an actual input-start lexer for the independently specified
flat lexical subset: ASCII identifiers/proc identifiers/keywords, numeric
tokens, fixed operators/punctuation, whitespace, comment and newline, EOF.
Refuse unsupported quote/interpolation/continuation/error paths with no
partial result. Compare complete token sequence, keyword indices, UTF-8
byte spans/provenance and numeric lexical diagnostics against actual Rust
lexer/Lean corpus. No general lexer/parser or self-hosting claim.

## Motivation
LAB-24 matched 4,158 numeric tokens at supplied oracle starts. The crucial
new question is whether real boundary discovery and lexical precedence
compose correctly without oracle assistance or Rust translation. Existing
Rust/Lean sources pin exact identifier/keyword and fixed-token precedence
including hyphenated identifiers and E>> before E>. Full XSH-in-XSH remains
held in production; this isolated Lab evidence can reduce future risk.

## Design
- Hypothesis/disproof: for predefined eligible whole-source rows, scanning
  from byte zero to EOF yields exact lexical output; for ineligible rows
  scanner refuses explicitly rather than admitting truncated or unmodeled
  syntax. Any wrong admission or mismatch falsifies the current subset.
- [Frozen experiment](../../lab/evidence/refresh/2026-12-27-lab27-flat-lexer.md)
  defines exact source/oracle, independent admission mask, controls and
  limits. Reuse actual LAB-24 numeric scanner source, exporting its existing
  pure functions without changing semantics. No oracle-provided token starts.
- Deliverable: isolated typed XSH scanner, exact corpus selection digest,
  token/span/keyword/diagnostic comparison and negative witnesses. No
  production edits, compiler/link, native throughput, model calls or spend.

## Alternatives considered
Full lexer from scratch (too many quote, interpolation, nesting and
diagnostic paths at once); another isolated identifier-only oracle-start
probe (does not test composition); flat subset with genuine source-start
dispatch and honest refusal (this study).

## Open questions
Remaining full quoted literal/context/continuation rules, malformed Unicode
diagnostic rendering, grammar/parser and native path remain unknown. Does
the subset's actual full-source boundary discovery cover real files or
primarily representative token pairs? Report both separately.

## Decision
Pending.
