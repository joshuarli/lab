# LAB-8: On live `xsh@93f6b993`, how much warm startup cost is still decode/verify (XSH-483), and how do we close the resealed proof-table trust gap?
Status: completed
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
**Audited against accepted XSH-483 RFC; trust-model options quantified** (2026-12-25 UTC,
`xsh@93f6b993` / rebased `375bafb2`, `--profile verification`, quiet window on
`showcase/jq.xsh -- --help`, 4,740 lines, `chmod 0700` cache dir):
- `empty.xsh` baseline: **`12.34 ms`**
- Cold miss (`1_cold`): **`215.25 ms`** (`xsht runtime-stats`: parse `17.91 ms`, check `125.01 ms`, lower+verify `66.83 ms`, exec `1.83 ms`)
- Provisional hit (`2_provisional`, full verify + promote `XSHPRF01`): **`133.77 ms`**
- Promoted trusted hit (`3_promoted` / `4_trusted` / `5_trusted2`): **`20.89–22.11 ms`**
  - **End-to-end speedup:** **`10.3×`** vs cold (`215.25 -> 20.89 ms`), **`6.4×`** vs provisional (`133.77 -> 20.89 ms`).
  - **Excess-over-empty speedup:** **`23.7×`** vs cold (`202.91 -> 8.55 ms`), **`14.2×`** vs provisional (`121.43 -> 8.55 ms`).
- Oracle re-derivation (`XSH_PREPARED_CACHE_ORACLE=1`): **`82.75 ms`** (`+61.8 ms` over `trusted`, `3.96×` slower end-to-end).
- **Accurate RFC alignment & terminology:**
  - The accepted [XSH-483 RFC](https://github.com/laputa-systems/xsh/blob/master/docs/rfc/XSH-483-proof-carrying-prepared-images.md) **explicitly accepted** the structural-always / semantic-trusted split (`tests/runtime/prepared_cache.rs` item-15 test demonstrates that documented design boundary, NOT a contradiction of the RFC).
  - **Accurate classification:** XSH-483's fast path is **structural-verified trusted caching** (memory safety guaranteed on every hit via `FullVerifier::verify_structure`, semantic proof tables trusted from an owner-only `0700`/`0444` cache bound to executable BLAKE3), NOT untrusted self-verifying proof-carrying code (PCC).
  - **Memory safety against arbitrary cache bytes:** Preserved (`verify_structure` runs unconditionally on every load; `ImmediateRow` consumers use checked indexing so forged in-bounds proof tables can panic or misroute in safe Rust, never cause UB).
  - **Restored / synced CI caches:** Cross the trust boundary (XSH-483 Open Question #2); executable-bound cache keys and static permissions do NOT authenticate semantic proof tables.
- **Comparison of disposition options (A/B/C/D):**
  - **A (Current trusted path, `20.89 ms`):** Lowest latency; relies on owner-only cache isolation; forged `in_place` marks stay memory-safe but can alter execution semantics in safe Rust.
  - **B (Implemented & qualified — lightweight local validator in `ProofBounds::check`, patch `0006`):** Enforces (1) strict post-order DAG acyclicity (`child < index`) on `ImmediateNode` and `ImmediateLazy` tables (closing cyclic-proof stack-overflow crash vectors in untrusted/corrupted cache files), and (2) `InPlaceClass::Operands | ExprValueBlock | StmtValue` tag-class eligibility on every `in_place[i] == true` mark (`O(|tags| + |nodes| + |lazies|)`, zero heap allocations). Passes **66/66** `runtime::prepared_cache::*` integration tests, refuses forged `0 -> 1` marks on scheduled instructions at load time, and preserves `XSH_PREPARED_CACHE_ORACLE=1` detection on conservative `1 -> 0` operand tampering.
  - **C (Full verifier `XSH_PREPARED_CACHE_VERIFY=full` / oracle `XSH_PREPARED_CACHE_ORACLE=1`):** Costs `1.32×–3.87×` extra warm latency (`+4.9 ms` to `+138.8 ms` per invocation on multi-module fleet CLIs).
  - **D (Conservative recomputation of `in_place` + `ImmediateRows`):** Requires full function-body walk; inferior to Option B for routine warm hits.
- **Multi-module fleet qualification (`target/verification/xsh`, quiet-window median of 5 runs, `XSH_PREPARED_CACHE=0` empty baseline = `8.12 ms` `[7.84, 9.75]`):**

| Real Fleet CLI | Uncached (`=0`) | Option B Warm | Option C Verify (`=full`) | Oracle (`=1`) | E2E Speedup | Excess-over-Empty Speedup | Verify / Opt B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `showcase/jq.xsh --help` | `203.17 ms` | `18.71 ms` | `67.76 ms` | `74.53 ms` | **10.86×** | **18.42×** | 3.62× slower |
| `xsh/dev/main.xsh --help` | `1079.74 ms` | `48.32 ms` | `187.10 ms` | `215.14 ms` | **22.35×** | **26.66×** | 3.87× slower |
| `stuff/xsh/upgrades/cli.xsh --help` | `249.70 ms` | `15.43 ms` | `20.34 ms` | `21.46 ms` | **16.18×** | **33.03×** | 1.32× slower |
| `stuff/xsh/fleet/cli.xsh --help` | `466.53 ms` | `17.68 ms` | `29.19 ms` | `29.15 ms` | **26.38×** | **47.93×** | 1.65× slower |

- **Disposition & accurate terminology:** Adopt **Option B** (`0006-fix-cache-validate-proof-DAG-acyclicity-and-in-place.patch`): zero measurable warm-hit latency overhead vs Option A, closes cyclic-node stack-overflow crash vectors and scheduled-instruction `in_place` forgery at load time, while keeping XSH-483's accepted **structural-verified + locally-checked trusted caching** boundary (NOT full proof-carrying code; semantic child-propagation marks remain trusted under local private-cache ownership and are auditable via `XSH_PREPARED_CACHE_ORACLE=1`).
- **Downstream owner:** XSH prepared-cache / XSH-483 campaign (`src/runtime/eval/indexed/full/structure.rs`, `tests/runtime/prepared_cache.rs`).

### Phase III Convergence Update (2026-12-25)
- **Disposition:** **ADVANCE hardened Option B** (`lab/singularity/patches-phase3/0003-fix-cache-bound-proof-DAG-depth-sharing-row-forest-a.patch`, rebased onto `xsh@d99a097c` with sidecar `KEY.proof-TAG.xshprep` support as commit `d9c4ba4c`).
- **Hardening beyond Phase II acyclicity:** `ProofBounds::check` now enforces strictly $O(N)$ structural bounds: `in_place` tag-class eligibility (`Operands | ExprValueBlock | StmtValue`), trailing `ImmediateRow::End`, `ImmediateNode` & `ImmediateLazy` strict post-order + forest (`in_degree <= 1`, eliminating $2^{60}$ diamond DoS) + `height <= HEIGHT_LIMIT` (`128`, eliminating stack overflow) + child kind/op checks + `Lazy => node == NO_NODE`, and `ImmediateRow` block-segment forest + iterative cycle & nesting-depth (`<= HEIGHT_LIMIT + 1`) validation.
- **Verification:** `30/30` `image_round_trip::` unit tests (including **28** adversarial `PROOF_FORGERIES` and honest eligible-tag oracle test); `74/74` `runtime::prepared_cache::*` integration tests (including new sidecar healing test `prepared_cache_refuses_resealed_forged_scheduled_in_place_and_heals_sidecar_proof`).
- **Quiet 7-round warm delta vs `xsh@d99a097c` (`stuff-repomod-help`):** `57.05 -> 56.86 ms` (**`-0.34%`**, zero regression), preserving **`116×` E2E / `130×` excess-over-empty** warm speedup over `6,476 ms` uncached. Trust classification remains **structural-verified + locally-checked trusted caching** (NOT untrusted PCC). See [PHASE-3-CONVERGENCE.md](PHASE-3-CONVERGENCE.md).




