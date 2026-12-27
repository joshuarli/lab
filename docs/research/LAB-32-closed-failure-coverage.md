# LAB-32: Can exact error families already give complete caller coverage?
Status: completed
Priority: P0
Effort: S

## Summary
Follow LAB-13's independent P2 finding in a bounded real caller decision:
when a Result already has one closed nominal failure family, can existing
typed capture/propagation plus an exhaustive nested family match avoid a
catch-all that silently classifies future variants? Is the remaining direct
Err-pattern spelling merely ergonomic or a demonstrated checker gap worth
a source-level proof proposal? Receiving projects: XSH and XLD
test/diagnostic owners. Check-only, no language implementation.

## Motivation
[LAB-13](LAB-13-typed-failure-sets.md) rejected broader inferred failure
sets on actual open fleet contracts and retained statement-match policy.
Its P2/P4 observations still need a focused real-caller decision.
Current XLD relocation vector and ARM tests select one known
EncodeError.OutOfRange then default all other errors to "misaligned",
although EncodeError has exactly two declared variants. A future third
variant would be silently misclassified. Existing production relocation
diagnostic code already binds and matches the exact family; its deliberate
fallback policy should not be changed blindly.

## Design
- Exact current source pins, real source-only rewrites and hypothetical
  added-variant check, typed capture controls and four already exposed
  corpus pairs are fixed in
  [registration](../../lab/evidence/refresh/2026-12-27-lab32-closed-failure.md).
- Use only the exact released xsht check; no consumer, model-authored
  program or service execution, no models, sealed data, core build or
  production branch edits.
- Compare direct Err payload spelling, explicit nested family match,
  inferred same-family capture, explicitly annotated union capture and
  open/foreign/partial/guarded/cleanup negatives.
- A complete match in a known family should not silently widen; broad
  Error, unknown sources, different families and partial patterns must
  remain conservative. Preserve existing rejection, cancellation and
  failure-cleanup contracts; no broad inference or statement-policy change.
- A source-only candidate rule is held until its actual compiler/checker
  corpus can be qualified. A successful workaround makes existing syntax
  the near-term guide, not evidence of author throughput.

## Alternatives considered
A broad union join or second failure channel is already rejected by
LAB-13's actual caller evidence. A targeted value-match coverage proof
might remove nested syntax, but must not count guards as exhaustive or
conflate unrelated nominal variants of the same name. Existing explicit
annotations and nested family checks are the baseline to beat.

## Open questions
Whether the current exact caller and exposed corpus evidence distinguishes
a real defect from documented shallow exhaustiveness; whether typed try
retains same-family and explicit union and rejects uncovered cleanup
sources; whether a later proof could admit a narrow direct spelling
without broader language or runtime changes.

## Decision
Existing nested explicit family matching provides future-variant coverage
for real XLD callers without language changes. All 14 fleet checks and
eight exposed corpus checks confirm this boundary; the open service
contracts still need residual Error coverage. Two distinct original
synthetic controls and a three-control minimal replay reveal a separate
Full verifier rejection of valid explicitly typed union capture (XSH
[#1714](https://github.com/laputa-systems/xsh/issues/1714), unclaimed).
Reject broader inference/coverage changes. Hold the verifier fix for
ordinary qualification with physical error provenance and fail-closed
budget/structure checks preserved; no product implementation here.
The [receipt](../../lab/evidence/refresh/2026-12-27-lab32-closed-failure.md)
preserves 40 original checks, invalid supplemental fixture syntax and
corrected bounded replay, actual diagnostics, assets and source cause.
