# LAB-38: Can print use one compositional explicit argument form?
Status: completed
Priority: P1
Effort: S

## Summary
Separate a recurrent exposed authoring error (bare names passed to print and
eprint) from a genuine removable language feature. Determine whether one
existing explicit idiom preserves the actual behavior or merely trades
one spelling for another. No production grammar or guide change.

## Design
[Registration](../../lab/evidence/refresh/2026-12-27-lab38-print-spelling.md)
fixes the exposed corpus, current source witnesses, checker-only replays and
isolated synthetic behavior controls. No author program execution, models,
sealed cases, compiler rebuild or fleet changes.

## Decision
Reject print grammar subtraction on current evidence. Exact 26 exposed
checker replays confirm 15 correctable bare-name/field diagnostics; 14
handwritten normal/forced runtime arms preserve exact outputs for tested
explicit forms. Grouped expressions work but existing lint discourages
simple grouped names, while compound interpolation is also linted:
there is no single clean surviving form under the current contract.
Prefer current simple explicit argument guidance. A confirmed misleading
fix suggestion for an unbound dotted literal is a separate narrow
[XSH #1715](https://github.com/laputa-systems/xsh/issues/1715) diagnostic
issue, not a grammar change. The [receipt](../../lab/evidence/refresh/2026-12-27-lab38-print-spelling.md)
preserves actual code, diagnostics, raw outputs and source pins.
