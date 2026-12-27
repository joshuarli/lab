# LAB-28: Does absolute-path cache identity cause repeated cold preparation in byte-identical agent worktrees?
Status: completed
Priority: P2 (assumed)
Effort: S

## Summary
Measure the independent new-checkout startup cost of XTS and XLD. Identify whether a future path-parametric verified prepared image merits an owner-reviewed design, not a cache bypass.

## Motivation
LAB-8 measured the verification residual on one jq checkout using old XSH. LAB-20 measured native package artifact rewrites, not interpreter cache reuse across worktrees. Exact XSH 4201fdd5 `src/prepared_cache.rs:132-178,324-345,370-499` binds entry locator to operand spelling/canonical path/importer, module roots/current directory and source bytes; replay also binds canonical resolution, existence and source contents. These safeguards remain required. Identical independent source copies may lose reusable semantic work even if no bytes differ. XSQLite 53fc58e261b5eb5739cd6c0b557250f4e0ff9756 is excluded: its agent contract disallows tuning/benchmark campaigns before C6 and it pins a different runtime.

## Design
- Hypothesis: a second exact source checkout using the same private cache directory misses and promotes independently. If both already hit trusted state or cold-minus-warm cost is small, reject this priority.
- Scope: existing published Crabc Linux x86_64 XSH and two real no-op CLI commands; no native compile, new engine, provider, proof reuse, program edits or production PR. Copy only disposable archives.
- Inputs, ordering, budget, controls and decision rule: frozen [receipt](../../lab/evidence/refresh/2026-12-27-lab28-worktree-cache.md). Compare cache-enabled/disabled stdout/status/stderr, including deliberate invalid source and clean repair; compare exact same-path A/A warm noise. Preserve source identity and diagnostic path.
- Deliverable: actual cache receipts, complete timings/size/control outcomes, independently executable controller, explicit defer/refine/reject.
 
## Alternatives considered
A persistent compiler daemon changes lifecycle/authority and was rejected in prior LAB-8. Content-only cache keys do not prove module resolution identity or diagnostic replay; reject shortcuts. Future context-independent portable image pieces would require new verified source-relative identity/relocation semantics, not a relaxed locator.

## Open questions
Whether ordinary trusted loads already amortize the entire cost across identical worktrees; whether current source-path obligations dominate residual costs. No promise of implementation.

## Decision
**REFINE**. The prospective materiality gate passed on both actual consumers: 116 expected outcomes, zero discrepancies; five ordinary fresh-cache rounds each. Identical second checkout independently missed, promoted then trusted. Median per-round cold-minus-warm B difference XTS **6.924s**, XLD **3.510s**, versus same-path A/A maximum41.36 / 76.91ms. One warmed checkout stores17.58 / 11.19 MB; both cost35.17 / 22.39 MB. Identical-file metadata/atomic replacement hit correctly; invalid UTF-8 with restored mtime refused exactly like disabled oracle; restoration hit. Instrumented xsht explicitly disables cache, so only actual xsh receipts establish warm state. Both exact source manifests unchanged. Detailed raw evidence and portable replay [here](../../lab/evidence/refresh/2026-12-27-lab28-worktree-cache.md).

Receiving XSH owner should consider a separately gated context-independent checked/lowered unit representation preserving exact resolution and source-slot relocation, not a relaxed cache key or existing proof reuse. Path/source labels and module layout are currently included in the serialized image; proof and absolute source semantics need an explicit verified contract. No candidate, no production changes, no broader speed claim. Reopen with owner-approved exact source, matched A/B path/negative diagnostic and verifier/tamper gates and actual current product qualification.
