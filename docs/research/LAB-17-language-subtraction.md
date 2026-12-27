# LAB-17: Subtract language mechanisms, not explanations
Status: completed
Priority: P0
Effort: L

## Summary
Which complete XSH language mechanisms can disappear while preserving fleet program behavior and reducing what authors must learn? Decide which candidates deserve an isolated experimental toolchain, independently of LAB-13 typed failure sets.

## Motivation
The Breakthrough research roadmap makes subtraction P0. The guide-only short arm in the December 25 guide study solved 22/96 first programs, and omission of the actual boolean spelling caused many failures. A shorter explanation is not a simpler language. The historical 450 exposed mistakes provide a checker regression screen, not an author-quality estimate.

## Design
- Hypothesis: some currently distinct syntax forms, implicit conversions, API protocol special cases, or runtime mechanisms can be removed entirely in favor of one existing compositional form, with an exact migration and less guide text. Preserve functionality; count semantics eliminated rather than renamed.
- Compare each independent candidate to best current XSH; identify its grammar/checker/runtime paths, legitimate callers and mistakes. Start from the published guide and current spec, classify mechanisms by syntax/type/runtime/API, then inspect their actual fleet callsites and accepted/submitted mistake pairs. Do not count comments, string literals, or regex matches without validation.
- For each candidate write exact surviving semantics, before/after real snippets, observable evaluation order/effects/failure/cleanup behavior, source migration rules and counterexamples. For apparent zero-use features inspect tests and declarations; absence from sampled fleet is not proof of uselessness. Exclude typed failure sets (LAB-13), ownership/representation experiments, model evaluation and sealed exams.
- Use pinned XSH and Lab plus Laputa/usr/XLD/XTS/XSQLite/XGit; register exact pins, corpus and guide identity in the study. At most six mechanistically independent candidates in the first paper screen; no new model calls. Corpus classification by author, accepted vs submitted, exact affected diagnostic and whether a mechanical rewrite preserves acceptance; replay the existing checker on the incumbent if available. Never execute generated programs on host. If exact source build or judge unavailable, label unresolved rather than claim differential parity.
- Decision: refine toward an isolated prototype only if an entire special rule or API is eliminated, at least one full guide instruction becomes unnecessary, all affected valid sampled programs have a mechanically specified equivalent including side effects, and no known mistake becomes a silent wrong program. A candidate with no material guide reduction, semantic counterexample or unbounded migration is rejected/deferred. No claim of agent gain from paper or checker replay.
- Deliverable: per-candidate table of exact affected fleet files and counts, guide lines/words removed, accepted/submitted corpus impact by author, paired examples, counterexamples and disposition; append the result to the registered evidence. For a qualifying candidate, define pinned experimental toolchain and matching guide/digests and await Luna evaluation after implementation/verification.

## Alternatives considered
Guide compression alone does not remove a language mechanism. Accepting additional spellings may improve author success but is not subtraction. An all-at-once redesign confounds effects; evaluate candidates separately.

## Open questions
Exact current-master executable availability and guide generation; contained judge availability; broad fleet inventory beyond the six pinned initial repos. Do not access sealed tasks or start xinfer.

## Decision
**Refine** only postfix control guard removal into a separate, preregistered
experimental toolchain, not a production change. All 757 guard-screened fleet
files parse-roundtrip with incumbent `xsht desugar`; all 97 affected exposed
accepted files parse-roundtrip and pass the incumbent checker with their exact
module fixtures. Compiler expansion eliminates all 7,226 fleet when/unless
keyword tokens, but formatting and other sugar also change; no behavioral or
author benefit measured. A matched guide edit removes 134 bytes/24 whitespace
words while actual all-sugar expanded fleet source grows 3%. Preserve Status
truth, guard evaluation order, return-if expressions, match guards, command
argv literals, failure/cleanup, and explicit migration diagnostics.

Defer bare command splice pending parser-backed command-only inventory; its
separate field-path restriction can potentially disappear, but many lexical
hits are list/yield splices. Reject/defer puns, map pair iteration, formatted
paths (RelPath checker counterexample), and run.status (statement/value
semantics and context costs). The [registered evidence](../../lab/evidence/refresh/2026-12-27-lab17-language-subtraction.md)
and [per-file screen](../../lab/evidence/refresh/2026-12-27-lab17-inventory.tsv)
record exact pins, corpus and guide identities, controls, counts and limits.
No generated program execution, no model calls, no production change. Owner
review and separate candidate qualification remain mandatory.
