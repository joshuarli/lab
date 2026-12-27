# LAB-47: Ordinary triple-string lexical and block margin composition
Status: running
Priority: P1
Effort: M

## Summary
Extend LAB-40 with ordinary noninterpolating plain triple strings. Reuse
the same exact flat composed lexical scanner and independent corpus.
Match full token boundaries and actual decoded text when parser literal
records independently supply it. Respect literal margin only when both
structural boundaries hold; refuse invalid parser margins/invalid
escapes or unsupported interpolation, preserving existing no-output
refusals. No other contextual string forms, full frontend, native
qualification or production edits.

## Design
[Pre-registration and source pins](../../lab/evidence/refresh/2026-12-27-lab47-block-strings.md).
Target actual Rust scanner and block-string chunk layout, parser
lexical-vs-semantic diagnostics. Existing official hand-written
literal-edge rows include structural whitespace, CRLF, tab, blank,
margin error and same-line suffix. Preserve exact prior selected
row identities and previous independent controls. Explicit refusal
of other forms and missing coverage; negative controls both layout
and invalid margin.

## Decision
Pending.
