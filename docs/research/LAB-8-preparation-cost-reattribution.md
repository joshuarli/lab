# LAB-8: On live `xsh@93f6b993`, how much warm startup cost is still decode/verify (XSH-483), and how do we close the resealed proof-table trust gap?
Status: accepted
Priority: P2 (assumed)
Effort: M

## Summary
Re-attribute warm preparation cost (decoding, structural verification, proof
loading) on `xsh@93f6b993` against XSH-483's historical 80–100% excess-CPU
finding, and evaluate the smallest Proof-Carrying Code (Necula, POPL 1997)
change that both reduces warm decode/verify cost and closes the resealed
`in_place`/`ImmediateRow` proof-table trust gap confirmed in LAB-2 step 1.
Receiving owner: XSH prepared-cache / XSH-483 campaign.

## Motivation
- XSH-483 (`docs/rfc/XSH-483-proof-carrying-prepared-images.md`) identified
  decoding and verification as ~80–100% of excess CPU over an empty script on
  warm Buildlib invocations.
- Since then, `program_image/proof.rs` (`XSHPRF01`) was implemented to persist
  `in_place` + `ImmediateRows` bound to executable fingerprint + BLAKE3(image).
- **LAB-2 step 1 finding (`2026-12-24-lab2-inventory.md`, item 15):**
  `FullVerifier::trust_image` (`structure.rs:L512`) validates `ProofBounds`
  (array lengths and index bounds) but does NOT check semantic equivalence of
  persisted `in_place` booleans or `ImmediateRow`s against the IR store unless
  `XSH_PREPARED_CACHE_ORACLE=1` is set (`proof.rs:L212-L244`). A hash
  establishes identity, not semantic correctness; serialized metadata must not
  authenticate itself.
- **Preserved decisions:** Do NOT resurrect the rejected general query-based
  compiler architecture; do NOT introduce a mandatory background compiler
  daemon.

## Design
- **Hypothesis and disproof.** (1) On `xsh@93f6b993`, promoted `XSHPRF01`
  cache hits already eliminate most verification CPU, leaving image decoding
  and cache-key validation as the residual warm cost. (2) A compact
  checkable witness or linear-time local check of `in_place`/`ImmediateRow`
  against `FullStore` closes the resealed-proof-table forgery vector at <5%
  warm overhead. Disproved if warm decode/verify is still >50% of excess CPU
  or if independent checking costs as much as full re-verification.
- **Inputs.** `xsh@93f6b993` (`--profile verification` / `--release`),
  `xsht runtime-stats --json`, warm vs cold cache invocations on empty script,
  `showcase/jq.xsh` (4,740 lines), and `core/lib/awk.xsh` (5,011 lines).
- **Method.**
  1. Measure cold miss, provisional hit, and promoted `XSHPRF01` hit via
     `xsht runtime-stats --json` (`project_parse_load`, `check_solve_fact_build`,
     `lower_verify_install`, `execution_exclusive`).
  2. Measure `XSH_PREPARED_CACHE_ORACLE=1` overhead vs normal `trusted` load
     to bound the cost of full re-derivation.
  3. Contrast PCC checkable witness cost vs `FullVerifier::verify_image` cost.
- **Controls.** Positive: uncorrupted promoted entry passes both normal and
  oracle modes. Negative: LAB-2 item 15 resealed `in_place` tamper test
  (`prepared_cache_resealed_in_place_tampering_passes_bounds_and_is_caught_by_oracle`).
- **Budget.** CPU only, zero model spend, quiet measurement window.
- **Decision rule.** Recommend the smallest PCC check if warm decode+check
  stays within the budget; otherwise document the exact trust assumption
  (cache directory ownership/mode + executable-bound provenance, not
  self-verifying PCC) for owner disposition.

## Open questions
Whether XSH-483's intended threat model relies on OS cache-directory isolation
(`0700` dir, `0444` entries) or aims for untrusted-cache PCC.

## Decision
**Measured & documented for owner disposition** (2026-12-25 UTC, `xsh@93f6b993`,
`--profile verification`, quiet window on `showcase/jq.xsh -- --help`, 4,740 lines,
`chmod 0700` cache dir):
- `empty.xsh` baseline: **`12.34 ms`**
- Cold miss (`1_cold`): **`215.25 ms`** (`xsht runtime-stats`: parse `17.91 ms`, check `125.01 ms`, lower+verify `66.83 ms`, exec `1.83 ms`)
- Provisional hit (`2_provisional`, full verify + promote `XSHPRF01`): **`133.77 ms`**
- Promoted trusted hit (`3_promoted` / `4_trusted` / `5_trusted2`): **`20.89–22.11 ms`** (`+8.55 ms` over empty — **23.7x reduction in excess prep vs cold, 14.2x vs provisional!**)
- Oracle re-derivation (`XSH_PREPARED_CACHE_ORACLE=1`): **`82.75 ms`** (`+61.8 ms` over `trusted`, i.e., `3.96x` slower).
- **Trust-boundary finding (confirmed live via LAB-2 item 15):**
  `prepared_cache_resealed_in_place_tampering_passes_bounds_and_is_caught_by_oracle`
  passes in `0.10s`, proving that `trusted` mode accepts a resealed tampered
  `in_place` proof table when `ORACLE` is unset. Thus XSH-483's current fast
  path relies on OS cache-directory isolation (`0700`/`0444`) + executable-bound
  provenance, NOT untrusted self-verifying PCC.
- **Recommendation:** No query-based compiler or daemon needed (`+8.55 ms` warm
  excess already beats the 10x target on `jq.xsh`). Owner to decide whether
  OS cache isolation is the formal threat model for `XSHPRF01` or whether to
  add a lightweight linear-time local check of `in_place`/`ImmediateRow`.
- **Downstream owner:** XSH prepared-cache / XSH-483 campaign.

