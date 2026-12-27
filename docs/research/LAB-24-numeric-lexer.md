# LAB-24: Can a real XSH lexer component be bootstrapped in XSH?
Status: running
Priority: P1
Effort: M

## Summary
Implement only XSH's existing numeric-token scanner in XSH, then compare
exact token tag and UTF-8 byte span, lexeme provenance, and numeric lexical
diagnostics against actual Rust lexer output checked by independent Lean
definitions. This is an isolated self-hosting feasibility screen, not a
second frontend, native generator, or production port.

## Motivation
XSH roadmap `f23d8dd335403a39f7f0ddcffd64080f2a46a124`, "XSH in XSH",
holds production until native coverage, language stabilization and
replaceable component qualification. [LAB-3](LAB-3-native-backend-lexer-slice.md)
qualified generated Rust backend on a lexical workload, not an XSH lexer.
The native runtime and compiler still depend on Rust. The real
`src/syntax/lexer.rs:518 lex_number` and `formal/Xsh/Syntax/Grammar/Lexer.lean:324
lexNumber` are a separable, stable-input byte operation with strong independent
oracles. Reimplementing this small subroutine probes language ergonomics and
semantic accuracy without chasing parser/checker architecture.

## Design
- Hypothesis/disproof: ordinary typed XSH can express complete existing
  numeric token boundaries, octal/float diagnostics and suffix decisions.
  One mismatched tag/span/diagnostic or refused valid oracle start falsifies
  this candidate. Negative controls must fail for both perturbed literal
  rules.
- Inputs, exact selection, budget and decision rule:
  [frozen preregistration](../../lab/evidence/refresh/2026-12-27-lab24-numeric-lexer.md).
- Scope: given *oracle-supplied numeric start offset* only, no boundary
  discovery, comments/strings/interpolation, complete lexer, semantic number
  decoding, AST, checker, native code or self-hosting bootstrapping claim.
  Read actual exposed syntax corpus artifact as data; do not execute any
  contained source programs. Keep full production verifier and current
  Rust/Lean independent.
- Deliverables: isolated XSH implementation, deterministic selection code,
  exact checks/provenance, manifest, pass/fail/limitations and next-step
  disposition. No current XSH source edits, no compiler build, no new
  model or infrastructure spend.

## Alternatives considered
Start with full lexer (too many independent literal/nesting/error paths
and no qualified native compiler), rewrite parser grammar (would depend
on full lexer), or port numeric token subroutine only (this controlled
screen). XTS scanner is a TypeScript frontend, not an XSH grammar oracle.

## Open questions
Does numeric token scanning suffice as a first independently proven XSH
frontend-in-XSH slice? Remaining source boundary discovery and native
qualification require separate real work. No full native performance or
bootstrap closure is claimed by this task.

## Decision
Pending.
