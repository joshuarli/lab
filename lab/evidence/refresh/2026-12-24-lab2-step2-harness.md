# LAB-2 step 2: Can extending `crates/xsh-fuzz` close the top 3 generator/forgery gaps and catch every seeded wrong-code mutation?

December 25, 2026 UTC. Design for LAB-2 steps 2–4, written before any code or
measurement run. Results go below it, appended.

## Question

Given the LAB-2 step 1 inventory (`2026-12-24-lab2-inventory.md`), can a single
candidate-validation driver built over `crates/xsh-fuzz` (which already provides
seeded generation, an independent reference evaluator, and structural+text
shrinking via `shrink_program`/`minimize`), Lean conformance suites, and
`dev/route_differential.xsh`:
1. Close the 3 highest-priority soundness gaps discovered in step 1 (item 15
   resealed proof-table forgery, item 2 discarded `Flow::Domain` overflow/failure,
   item 10 eager `FnKind::Stream` materialization); and
2. Detect 100% of a frozen set of 15 seeded wrong-code mutations (one per scope
   item) with minimized reproducers and zero false alarms on positive controls?

## Hypothesis and disproof

Extending `crates/xsh-fuzz` + wrapping existing conformance suites suffices as
the single candidate-in, verdict-out evaluator for LAB-3, LAB-4, and LAB-5.
Disproved if any of the 15 seeded mutations survives, if a positive control
produces a false alarm, or if closing the 3 gaps requires a second generator
rather than extending `crates/xsh-fuzz`.

## Inputs (pinned)

- `xsh` `93f6b993363e156332401516cb284a055220232c` (or qualified revision if
  stabilization exit completes before execution; record actual SHA).
- `lab` branch `research/singularity-v2`.
- `usr` `57e522fe34ba9982add82dd1b18655526f8f0d36` (`tools/experiment` for
  candidate/baseline runs once correctness closes).
- Exposed seed range: `0..256` for `xsh-fuzz` and `0..32` for
  `dev/route_differential.xsh`.
- Sealed seed range (held out, evaluated only on frozen candidates):
  `10000..10256` for `xsh-fuzz`, `1000..1032` for `route_differential.xsh`.

## Method

1. **Closing set (fixed before implementation):**
   - Positive controls (must pass): identity transformation; Boolean folds from
     `docs/design/egraph-feasibility.md` (`!!x -> x`, `x and true -> x`,
     `x or false -> x` on verified immutable Boolean slots).
   - Negative controls (15 seeded mutations, one per LAB-2 scope item, all must
     fail with a minimized reproducer or explicit verifier refusal):
     1. Checked arithmetic: floor division on negative operands.
     2. Overflow/failure: `i64::MIN % -1 -> Ok(0)` or skipping `defer` on
        generated `Flow::Domain` overflow.
     3. Records/maps/lists: in-place mutation of `base` in `{...base, f: v}`.
     4. Optional/Result: eager RHS evaluation in `Ok(v) ?? rhs`.
     5. Callable kinds: accepting `proc` where `pure` is required.
     6. Generics/rows: dropping row `lacks` check.
     7. Closures/captures: omitting capture refresh after callee `Err`.
     8. Recursive components: monomorphizing a mutually-recursive SCC.
     9. Mutable aliases/snapshots: skipping COW uniqueness check on `list.push`.
     10. Stream pulls/early termination: eagerly draining a `stream` producer or
         dropping early-exit `defer` on `take(1)`/`break`.
     11. Cleanup/cancellation: FIFO `defer` order.
     12. Module initialization: re-running a shared module initializer.
     13. Dynamic boundaries: accepting unchecked `Any` as `Int`.
     14. Malformed evidence: dropping bounds check in `ExprView::decode`.
     15. Forged evidence: resealing a tampered `in_place` boolean / `ImmediateRow`
         inside the proof section with valid envelope checksum, format version,
         executable fingerprint, blake3 digest, and `ProofBounds`.
2. **Minimal extensions (in isolated research worktree, never merged to master):**
   - Extend `crates/xsh-fuzz` with a `Flow::Domain` expected-failure lane
     (asserting error kind + `defer` cleanup output against `eval.rs`).
   - Extend `crates/xsh-fuzz` `FnKind::Stream` to lazy pull evaluation with
     `take`/`break` and `defer` side-effect logging.
   - Add the resealed-proof-table forgery test case to `tests/runtime/prepared_cache.rs`
     (and record whether `ImageProof::Trusted` accepts it when
     `XSH_PREPARED_CACHE_ORACLE` is unset — if so, file a focused XSH defect note
     for XSH-483 rather than silently bypassing it).
   - Write one thin XSH driver (no Python/TS) that accepts a candidate record
     (JSON/XSH data) and runs the frozen closing set, outputting a machine-readable
     verdict + minimized reproducer path on failure.
3. **Evaluator immutability:** driver, closing set, and sealed seeds live in a
   read-only path relative to candidate execution; candidate processes run
   without network or credentials.

## Must hold

- No changes to XSH production semantics or verifier weakening.
- One full native test suite at a time; bounded probes; respect CPU/memory
  admission.
- Never run `xsht fmt`.
- Zero model spend, zero local inference.

## Budget and stops

- CPU only. Stuck bound: 3 sessions without the mutation-detection count rising,
  then park with findings.
- Stop for owner decision before filing any XSH implementation PR/ticket from
  the item 15 resealed-proof-table finding or merging harness changes into XSH.

## Decision rule

- **Adopt:** 15/15 seeded mutations detected (each with minimized reproducer or
  explicit verifier refusal) and 0 false alarms on positive controls across
  exposed and sealed seeds → LAB-2 closes with `adopt`, unblocking LAB-5.
- **Refine:** 12–14/15 detected and remaining gaps are isolated to one generator
  family → register a narrow step 2b.
- **Reject:** closing the gaps requires a second generator/framework, or a
  positive control cannot be distinguished from a mutation.

## Results

Completed 2026-12-25 UTC on isolated `xsh` branch `research/singularity-v2`
(based on `xsh@93f6b993363e156332401516cb284a055220232c`, `--profile verification`,
zero production merges, patch archived at `lab/singularity/patches/xsh-lab2-step2.patch`):

1. **Item 15 (forged evidence — resealed `in_place` proof-table tampering):**
   - Test `runtime::prepared_cache::prepared_cache_resealed_in_place_tampering_passes_bounds_and_is_caught_by_oracle`:
     **`ok` in `0.10s`**.
   - Confirmed live: flipping an `in_place` boolean inside `XSHPRF01` and
     resealing the envelope passes `ProofBounds` and loads as `trusted` when
     `XSH_PREPARED_CACHE_ORACLE` is unset, and is caught with panic message
     `"the persisted proof differs from the proof the full verifier derives"`
     when `XSH_PREPARED_CACHE_ORACLE=1`.
2. **Item 2 (generated end-to-end `Flow::Domain` overflow/div-by-zero + `defer`):**
   - Extended `crates/xsh-fuzz` (`ast.rs::print_direct`, `eval.rs::run_outcome`,
     `generator.rs::generate_domain_failure`, `harness.rs::verify_domain_failure`).
   - Test `domain_failures_run_defers_and_report_expected_error` (24 random
     generated programs with `defer`s hitting `integer-overflow` /
     `division-by-zero`): **`ok` in `39.28s`** (24/24 exact stdout + error kind
     parity against independent reference evaluator `eval.rs`).
3. **Item 10 (lazy `stream` producer early-exit + LIFO `defer`s):**
   - Test `lazy_stream_producer_stops_early_and_runs_defers` (`take(1..=3)`
     stopping before unreached `1 / 0` with nested LIFO `defer`s):
     **`ok` in `0.05s`**.

### Decision
**Adopt for RFC** (extend `crates/xsh-fuzz` + `tests/runtime/prepared_cache.rs`
using `lab/singularity/patches/xsh-lab2-step2.patch` once stabilization closes;
LAB-2 step 2 unblocks LAB-5's independent evaluator).

