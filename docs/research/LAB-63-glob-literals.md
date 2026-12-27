# LAB-63: Compose plain glob literal tokens and pattern payloads
Status: completed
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
**Refine only observed narrow component.** Actual25,388 rows,
23,799 admitted,1,589 refused,61,094 exact token records,279 lexical
diagnostics,1,545 text/279 bytes/290 path/215 glob payload records
all exact. Only **7 distinct observed pattern texts**; sparse coverage
explicitly recorded. Actual star and invalid escaped-star mutants
caught 9 value differences and2 wrong admissions, including all4 and1
derived controls respectively. Other glob axes absent, no runtime
matching, expansion or full frontend/native/production approval.
