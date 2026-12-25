# LAB-7: Can effect-sensitive stream fusion eliminate intermediate allocations on XSH record pipelines without breaking pull counts, errors, or cleanup?
Status: completed
Priority: P2 (assumed)
Effort: M

## Summary
Apply Stream Fusion (Coutts, Leshchinskiy & Stewart, ICFP 2007) adapted to
XSH's strict evaluation, checked errors, observable effects, and `defer`
cleanup. On the canonical filter-map-reduce pipeline over statically known
records, determine whether fusing pipeline stages into one loop removes up to
90% of intermediate allocations while preserving exact pull counts, early-exit
`defer` ordering, and error provenance. Receiving owner: XSH lowering /
performance campaign.

## Motivation
- Coutts et al. (ICFP 2007) eliminate intermediate lists by representing
  producers as non-recursive stepper functions (`Done | Skip | Yield`) and
  applying fold/unfold + constructor specialization.
- XSH is **strict**, not lazy Haskell: an empty effect bound `[]` does NOT
  imply observational purity (`print`/`eprint`, integer overflow, div-by-zero,
  divergence, `defer` cleanup, stream pull counts, and ordered map semantics
  remain observable).
- `dev/performance/abstraction/pipeline-{a,b}.xsh` and `stage-{a,b}.xsh`
  already isolate pipeline/stage overhead in XSH; `bench/stream-stage-cost.xsh`
  measures per-stage stream cost.

## Design
- **Hypothesis and disproof.** Fusing statically-known `where`/`map`/`reduce`
  stages over a local list or total producer into one `ImmediateRow`/loop body
  removes >=80% of intermediate execution allocations on eligible pipelines
  while preserving 100% of pull-count, error-order, and `defer` invariants.
  Disproved if fusion requires weaker error-order or pull-count semantics, or
  if per-item boxing dominates over intermediate list allocation.
- **Scope and non-goals.** Record projection, `where`, `map`, `take`, `reduce`
  pipelines over statically known `List[Record]` / `Stream[T]`. Non-goals:
  importing Haskell laziness, reordering observable side effects, fusing across
  unverified dynamic boundaries.
- **Inputs.** `xsh@93f6b993`; `dev/performance/abstraction/{pipeline,stage}-{a,b}.xsh`,
  `bench/stream-stage-cost.xsh`, plus a canonical filter-map-reduce record
  kernel with `xsht runtime-stats --json` attribution.
- **Method.**
  1. Measure baseline allocation count/bytes and wall time on unfused
     `records | where ... | map ... | reduce ...` vs single-loop fused XSH
     using `xsht runtime-stats --json`.
  2. Enumerate exact side-conditions for sound fusion in XSH (no `defer`
     interleaving change, exact pull count under `take(k)`/`first`, exact first
     failing element error & span, exact `Float`/ordered-map semantics).
  3. Validate fused vs unfused equivalence through LAB-2 (including lazy
     `FnKind::Stream` early-exit `defer` negative controls).
- **Controls.** Negative: pipeline where stage 1 fails on element 3 and stage
  2 fails on element 1 (fusing must still report element 1's stage-2 failure
  under pull-based streaming, NOT element 3's stage-1 failure — whereas eager
  list staging reports element 3 first! Fusion must therefore respect whether
  the source is a lazy `Stream` vs eager `List`).
- **Budget.** CPU only, zero model spend, quiet measurement window.
- **Decision rule.** Adopt for RFC if >=50% allocation reduction is measured on
  the canonical kernel with 0 LAB-2 divergences and explicit eager-vs-lazy
  soundness conditions.

## Open questions
Requires LAB-2 step 2's lazy `FnKind::Stream` oracle for full adversarial
validation.

## Decision
**Implemented & qualified in Phase II (`xsh@375bafb2`, patches `0004` + `0007` + `0008`, zero source changes to pipelines).**
- **What was implemented in XSH (`src/runtime/value.rs`, `indexed_run/pipeline.rs`, `indexed_run/serial_pipeline.rs`):**
  1. `StreamValue::take_int_range` / `LiveStream::take_int_range` guarded on exclusive `Arc::strong_count(&source.state) == 1` (preserving `stream-canceled` semantics for aliased handles per `docs/SPEC.md §13.2`), feeding `IndexedPipelineItems::IntRange` without per-item mutex locks or `Value` boxing.
  2. `IndexedPipelineItems::SharedSlice` borrowing `Arc<Vec<LoweredValue>>` without cloning the backing vector up front.
  3. `IndexedIntExpr::Field { binding, field }` + `IndexedScalarExpr::RecordInt2` + `rem_pow2_zero_parts` inside `IndexedScalarExpr::eval_values`, enabling zero-frame-roundtrip scalar evaluation of record-field predicates, record-producing `map` stages, and `fold`/`reduce` accumulators.
  4. `IndexedSerialState::Fold` serial terminal fusion when `prefix.is_empty()` or `initial` is a pure immutable literal (`ExprInt`, `ExprPreparedConstant`, etc.), preserving exact side-effect order whenever `initial` can read mutable state or fail.
- **Quiet-window measurements (`target/verification/xsht runtime-stats --json`, median of 5 runs, single worker, exact output `1874975000`):**
  - Unfused baseline (`xsh@93f6b993`, Phase I): `137.64 ms`, `100,196` allocs, `10.76 MB`.
  - Manual `for`-loop witness (`lab7_50k_manual_loop`): `14.82 ms` `[10.36, 16.69]` (`10.83 ms` CPU), `129` allocs, `9.5 KB`.
  - **Automatic streaming record pipeline** (`range(0, 50000) |> map { |i| {id: i, val: i*3+1} } |> where { |r| r.id % 2 == 0 } |> map { |r| r.val + 1 } |> reduce(0) ...`, unmodified idiomatic XSH): **`17.25 ms`** `[17.19, 19.47]` (**8.0× faster than baseline; recovers 95.8% of the `137.64 -> 12.02 ms` execution opportunity**), **`180` allocs** (**99.82% fewer allocations**), `1.06 MB`.
  - **Automatic scalar range pipeline** (`range(0, 50000) |> where |> map |> reduce(0)`): **`11.98 ms`** `[11.80, 12.22]` (**at parity with manual `for`-loop witness**), `174` allocs.
  - **Automatic list-backed record pipeline** (`let items = [{id: i, val: i*3+1} for i in range(0, 50000)]; items |> where |> map |> reduce(0)`): **`69.86 ms`** total (`56.52 ms` `ListComp` construction + `~8–13 ms` for the entire 3-stage pipeline — faster than a manual `for r in items` loop at `71.91 ms` total / `15.39 ms` loop body!), **`206` allocs** (**99.79% fewer allocations** than `100,196`!).
- **Honest limitations retained:**
  - `reduce(0)` after a non-empty serial prefix still triggers one intermediate `Vec` materialization (`1.05 MB` on 25k survivors; `8.39 MB` on `pipeline-b.xsh`'s 133k survivors) because `lower_configured_pipeline_stage` wraps `initial` in a non-literal wrapper expression node when `prefix` is non-empty (whereas `range(200000) |> reduce(0)` with empty prefix allocates only `12.7 KB`). Unwrapping pure constant-bound initializers is a small follow-up once the wrapper tag is inspected.
  - `ListComp` construction (`56.52 ms` for 50k items) still evaluates one frame per element; `ListComp` producer deforestation remains future work.
- **Negative controls & parity verified (`tests/xsh/singularity-phase2-controls.xsh`, default + `XSH_INTERNAL_TEST_FORCE_FRAMES=1`, plus 94/94 core XSH native pipeline/parity/oracle tests):**
  - `var init = 0; [1,2,3] |> tee { |_| init = 10 } |> fold(init)` stays materialized and evaluates to `16` (not `6`).
  - Aliased `let s = range(0, 10); s |> take(3) |> collect(); s |> collect()` preserves `stream-canceled`.
  - Checked arithmetic overflow inside fused `fold` reports `integer overflow`.
  - Live `stream` producer `defer` cleanup runs cleanly on early `fold` error.
- **Downstream owner:** XSH lowering / runtime (`src/runtime/value.rs`, `indexed_run/serial_pipeline.rs`, `indexed_run/pipeline.rs`).

### Phase III Convergence Update (2026-12-25)
- **Disposition:** **PARK `0004` + `0008` in the interpreter; KEEP `0007` negative controls; carry the validated legality contract into native lowering.**
- **Matched-source 5-round interleaved ablation (`XSH_PREPARED_CACHE=0`, identical source & runtime inputs):**
  - Phase II's `8.0×` (`137.64 -> 17.25 ms`) figure confounded `RecordInt2` (`0005`) and `sum` vs `fold(0)` (which lacked `FullTag::IntInt`) across mismatched sources.
  - On matched sources: `stream-rec2-sum` `128.37 -> 67.92 ms` (`1.89×`), `stream-rec3-sum` `144.93 -> 88.01 ms` (`1.65×`), `list-rec2-sum` `138.89 -> 76.13 ms` (`1.82×`), `list-rec3-sum` `161.34 -> 106.04 ms` (`1.52×`), **`stream-scalar-sum` `52.11 -> 59.80 ms` (`0.87×` REGRESSION)**, **`list-scalar-fold` `177.18 -> 184.88 ms` (`0.96×` REGRESSION)**.
- **72-case differential audit:** 12 adversarial cases covering all 14 legality invariants + 60 seeded multi-stage pipelines comparing `master` vs `phase2` vs `phase2 FORCE_FRAMES=1` achieved **72/72 exact semantic agreement**.
- **Rationale:** Adding 389+ LOC to a specialized interpreter pipeline evaluator for `1.52–1.89×` on record streams while regressing scalar pipelines (`0.87×`) does not justify permanent interpreter maintenance when native compilation (`experiments/native-lex`) + general structs achieve `45–71×`. See [PHASE-3-CONVERGENCE.md](PHASE-3-CONVERGENCE.md).




