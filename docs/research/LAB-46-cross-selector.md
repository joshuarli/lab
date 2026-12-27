# LAB-46: Does the same XTS entry reuse preparation across real command selectors?
Status: completed
Priority: P1
Effort: S

Question: ordinary cold preparation allocates heavily (LAB28/29). Is repeated dependency/check work across different commands of one identical actual CLI entry already avoided by prepared-product reuse, or is there a concrete incremental scope gap? Keep this separate from cross-worktree reuse LAB28/36/41 and source-fact publication LAB34. No semantic changes, no timing, no source or cache-key modifications.

Pinned current XTS 296bb3346211fa91a6b28aeca644ea636430ac5c manual args entry and published XSH4201 Crabc exact binary. XLD source also manually dispatches, no selected-cli marker. Test one real XTS project and three distinct valid operations + one invalid selector using same exact source/checkout and one shared private cache; independent off status/output and checked expected program artifacts.

[Prospective protocol and exact source proof](../../lab/evidence/refresh/2026-12-27-lab46-cross-selector.md). Entry cache hit receipts and exact source short-circuit are evidence of reuse, **not** measured checker-body/dependency counts. If each warm selector hits existing whole-entry image and outputs match, record negative incremental opportunity; do not invent selected-command optimization or relax key/verification. If misses, record exact scope/receipt and defer independent diagnosis. Stop on output mismatch/resource guard, preserve actual results.

## Result
Negative: all eight preregistered real controls pass; initial checked product miss/store, three distinct later selectors hit same whole image, exact source, outputs and invalid usage unchanged. No selector-specific optimization warranted in this tested complete-entry route. Raw receipts/source proof in evidence page above. No measured checker-body or speed claims.
