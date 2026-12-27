# LAB-13 typed failure sets: registered paper study

## Design (frozen before program inspection and execution)

Question and thresholds follow [LAB-13](../../../docs/research/LAB-13-typed-failure-sets.md) at lab `6287950d6b94ee05ef481804befccd6989f0022d`. No prototype, author calls, sealed tasks, production edits, or inference checkpoint.

- Hypothesis: coverage of known Result error families detects real late stops; exact inferred unions improve concrete caller handling. Disproved if all newly rejected matches are deliberate, or almost no sampled callers act differently.
- Source pins: XSH master `f23d8dd335403a39f7f0ddcffd64080f2a46a124`; XLD `d8d1005c52674a5239e265ba6b7322ba22965c69`; XSQLite `f50f29c5291853b6676bd9bda186119c62f99087`; Laputa `5693b592aa3eaf103e752047f32b6e991b625616`; usr `0b76e9fdc450376f1f9c1d41ab8eb5242b417c55`.
- Runtime: no exact master release in current release listing. Latest published prerelease `4201fdd5ccafb958839a81aa25558a671ed31d9c` static Linux x86-64 Crabc artifact; xsht SHA-256 `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`, xsh `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`. Reproduce P1–P5, positive/negative outcomes, then inspect pinned master and release checker for drift; do not label release observations master measurements. Source archive hashes appended to results.
- Coverage: inventory known-error matches in four source trees including tests; identify actual patterns and definition/use resolution; distinguish deliberate residual handling, real late failure, uncertain/unresolved. Derive rule for family, union, record, open Error; no existing wrong-program diagnostic relaxed, public signatures remain explicit, cancellation visible. Report any incomplete coverage honestly.
- Inference sample: after coverage, before inspecting sampled callees, preselect five real explicit/broad Error caller programs in Laputa/usr using deterministic path/name order across the two repos, prefer complete in-repo caller-to-callee chains, exclude tests/fixtures/generated/vendor and unresolved external-only chains; freeze identities in append-only results before reading their callee error sets. Trace at least two levels, host operations included, compare conservative exact set with best current XSH rewrite. Treat plain Error as open unless checker proves finite types; do not equate known origin descriptions with a closed type.
- Budget: paper source+five test cases and necessary focused controls only, zero model calls; five caller programs maximum, no prototype. Stop after coverage if it settles coverage independently. If source/host access or inventory fails, report inconclusive rather than extrapolate.
- Decision: at least one real unhandled error and one-page rule -> recommend coverage RFC; if all deliberate reject statement change and decide P2/P4 independently. At least two of five callers would act differently AND no public set exceeds five -> recommend prototype for subsequent owner decision; otherwise retain widening and explain. Inconclusive evidence is not a pass. Outcomes adopt/refine/defer/reject/inconclusive, no merge authorization.

## Results

Pending.

### Coverage first-pass and inference sample registration

The published P1–P5 results reproduce the reported outcomes; actual P3 reaches a late match failure. The direct checker files `pattern.rs`, `stmt.rs`, `expr.rs`, `infer_return.rs`, `callable_application.rs` and SPEC are byte-identical in pinned master and the published 4201 source. A native-highlight-assisted lexical screen shortlisted 8 possible missing-fallback groups across 6,165 screened match groups, 2,116 regular .xsh files, with 18 unresolved files and no typed exhaustive-coverage proof. The shortlist includes 4 complete XSQLite success-enum matches, two actual whole-result binding catchalls, one false match head, and one deliberate Laputa test trap. This does not establish a production failure. Detailed follow-up classifications and limitations below.

Preselected five explicit broad Error functions (distinct programs, before reading their failure sets) by source path order among production code or actual release automation with a caller/host chain, three Laputa/two usr; bridge labs/test helpers excluded. Identities frozen here before call-chain examination:

1. Laputa `build-installer-common.xsh:4 arch_envs`.
2. Laputa `build-installer-image.xsh:495 profile_bundle`.
3. Laputa `ci/changes.xsh:204 passed_on`.
4. usr `host/alpine/continue.xsh:40 unmount_below`.
5. usr `host/alpine/continue_state.xsh:106 read_state`.

If a chosen case lacks a second in-repo call level, follow the actual intrinsic/host leaf and record depth limitation instead of silently replacing it after seeing the result.
