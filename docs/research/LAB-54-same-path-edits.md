# LAB-54: Do valid same-path source edits and exact restores preserve preparation correctness and reuse?
Status: completed
Priority: P1
Effort: S

The fixed-checkout XLD version command has a real ordinary comment in an imported argument-table dependency and an observable version constant in an imported leaf. Unlike metadata-only touches, identical replacements or invalid UTF8 in LAB28, change actual valid UTF8 bytes without changing source length/path/line count, then reverse exactly. Does cache content identity correctly invalidate edited full preparation even when inode/mtime match, cache each new valid variant and reuse existing exact original after restore? No semantic-equivalence cache shortcut, proof relaxation or production changes; no timing, native build, cross-worktree/selector or XSQLite work.

[Preregistered exact edit spans, expected outputs and 11 fixed controls](../../lab/evidence/refresh/2026-12-27-lab54-same-path-edits.md). Confirm actual receipt/manifest/whole-image history and byte-level output; if useful existing behavior, negative optimization finding, no code. Preserve any mismatch and stop, no source repin.

## Result
All11 actual controls pass, both valid content edits miss then independently hit, each exact restoration trusted original hit. Comment changed bytes still invalidates whole image safely despite unchanged output. No bug or missing restore reuse in this case; no semantic-equivalence shortcut, allocation/timing claim, or source change. Exact receipts retained.
