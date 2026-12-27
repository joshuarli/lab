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
