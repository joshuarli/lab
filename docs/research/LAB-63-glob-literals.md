# LAB-63: Compose plain glob literal tokens and pattern payloads
Status: running
Priority: P1
Effort: M

## Summary
Extend LAB-59 with actual g-prefix single/triple GlobString lexical
tag8 and exact independent parser pattern text. Distinct from path
and ordinary Str. No evaluation of runtime glob matching/expansion
or filesystem paths. Reject invalid lexical escapes and decoded UTF8,
conservatively refuse unescaped interpolation-like markers. No raw
glob form in actual pinned grammar.

## Design
[Pre-registration and exact source pins](../../lab/evidence/refresh/2026-12-27-lab63-glob-literals.md).
Actual lexer/parser literal records, fixed prior corpus, metacharacter
preservation and strict unknown escaped-star admission controls.
Parser text is not pattern evaluation or validation. No production,
native/full frontend qualification or compiler build.

## Decision
Pending.
