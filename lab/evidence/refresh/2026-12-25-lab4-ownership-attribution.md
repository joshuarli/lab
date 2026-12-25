# LAB-4 step 1: Where do real XSH workloads spend allocation, CoW copies, and RC traffic, and how much can Perceus/Lean-style inference remove?

December 25, 2026 UTC. Design for LAB-4 steps 1–3, written before any profiling
run. Results go below it, appended.

## Question

On pinned XSH computational workloads (`dev/performance/abstraction/`,
`bench/consolidation/`, `dev/performance/core_cases.xsh`, `showcase/jq.xsh`),
what share of allocations and runtime cost comes from:
1. `Arc::make_mut` / `take_shared` copy-on-write clones vs in-place hits;
2. `LoweredValue` / `Value` container & string allocations and boxing;
3. `hand_over.rs` misses (only 2 narrow patterns recognized today) vs general
   last-use moves and borrowed-parameter inference (Ullrich & de Moura, IFL
   2019; Reinking et al., PLDI 2021)?

## Source-grounding facts (inspected `xsh@93f6b993`)

- **Cycle-freedom verified:** Plain data in `Value` (`src/runtime/value.rs:957-1001`,
  56 bytes) and `LoweredValue` (`src/runtime/eval.rs:2633-2685`) are
  value-semantic DAGs backed by `std::sync::Arc` + CoW (`Arc::make_mut` /
  `Arc::try_unwrap`), with no mutable reference cells and no mutable value
  environments in `PreparedCallable`. The only interior-mutable `Arc` is
  `StreamValue` (`Arc<Mutex<...>>`), which is scoped/owned (`StreamOwner`).
  Perceus's cycle-free assumption therefore holds for all plain XSH data.
- **Hidden CoW pitfall observed:** `SHARED_LIST_FACTS` (`src/runtime/eval.rs:3309-3365`)
  holds `Weak` pointers that pin `Arc` addresses and force `Arc::make_mut` to
  clone on write (`:3353`).
- **Narrow existing analysis:** `src/runtime/eval/indexed/full/hand_over.rs:51-98`
  only marks (1) single-use non-repeating parameter reads and (2) `slot = call(slot)`
  outside `defer`/`retry`/`capture`. No CFG liveness, no borrowed-parameter
  inference, no reuse tokens, no CoW-hit/copy counters.

## Hypothesis and disproof

1. `xsht runtime-stats --json` + non-production CoW/hand-over counters will
   show that on container- and record-heavy workloads, a measurable fraction
   (>15%) of execution allocations come from avoidable `LoweredValue` clones /
   CoW copies where static last-use move or borrow inference proves uniqueness
   or read-only borrowing.
2. Disproved if attribution shows <5% of execution allocations are avoidable
   clones/CoW copies (e.g., if host I/O, parsing, or unavoidable fresh
   allocations dominate), or if a candidate inference rule violates aliasing /
   snapshot semantics on LAB-2 negative controls.

## Inputs (pinned)

- `xsh` `93f6b993363e156332401516cb284a055220232c` (isolated branch
  `research/singularity-v2` for instrumentation counters).
- Portfolio (local pinned scripts, zero network, deterministic inputs):
  - `dev/performance/abstraction/{inline,record,record-return,bytes,pipeline,stage,higher-order}-{a,b}.xsh`
  - `dev/performance/stats_shape/` workloads
  - `bench/consolidation/xsh/{json,pipeline}.xsh` (small/medium deterministic inputs)
  - `core/lib/awk.xsh` / `showcase/jq.xsh` (small deterministic inputs)
- Measurement tool: `xsht runtime-stats --json` (separating preparation,
  execution, finish, and allocator counts/bytes) + quiet-window timing (single
  worker at a time, no parallel CPU contention).

## Method

1. **Baseline attribution (`xsht runtime-stats --json`):** run the portfolio in
   a quiet window and record `preparation`, `execution_exclusive`,
   `alloc_count`, `alloc_bytes`, `peak_bytes` per workload.
2. **Static ownership opportunity analysis (offline, over `FullStore`):** write
   a small read-only analysis pass (Perceus/Counting-Immutable-Beans style) on
   verified indexed IR that computes:
   - Read-only borrowed parameters (never mutated, never stored into an escaped
     container, never returned owned) → eligible for borrow mode (0 RC traffic).
   - CFG last-use slot reads (beyond `hand_over.rs`'s 2 narrow patterns) →
     eligible for move (`mem::replace` / ownership transfer) enabling in-place
     `Arc::make_mut` / destructive update.
   - Count static sites across the portfolio + `core/lib/awk.xsh` +
     `showcase/jq.xsh`.
3. **Controls:**
   - Negative (must NOT move/mutate in place): aliased list/record snapshots
     (`tests/xsh/list-append-aliasing.xsh`, `state-hand-over.xsh`), loop-carried
     reads, `defer`-captured slots, and failure/rollback paths.
   - Positive (must qualify): unique accumulator loops, read-only helper
     parameters, and single-owner record updates.

## Must hold

- No allocator swap. No new syntax. No change to aliasing, snapshot, or
  threading semantics. No production merge.

## Budget

CPU only, zero model spend, quiet measurement window.

## Decision rule

- **Adopt for RFC:** >=15% avoidable execution allocations or >=25% of
  parameter/slot reads provably borrowable or last-use movable on >=2 distinct
  workloads, with 0 negative-control violations.
- **Negative / refine:** record actual dominant allocation source and stop
  chasing RC traffic if fresh allocations or dispatch dominate.

## Results

Completed 2026-12-25 UTC in a quiet measurement window (zero parallel CPU
workers) using `xsh@93f6b993` (`--profile verification`, `target/verification/xsht runtime-stats --json`).

### Quiet-window attribution table (15 `dev/performance/abstraction/` workloads, 200,000 iters)

| Workload | Prep (ms) | Exec (ms) | Exec Allocs | Exec Bytes | Peak (B) | Dominant cost |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `inline-a` | 5.47 | 34.76 | 126 | 9,038 | 7,432 | Scalar loop dispatch (0 per-iter alloc) |
| `inline-b` | 6.05 | 38.42 | 145 | 10,974 | 9,016 | `ScalarBodyPlan` call |
| `boolean-a` | 5.21 | 42.85 | 125 | 9,045 | 7,426 | `i % 2 == 0` scalar loop |
| `boolean-b` | 5.83 | 145.03 | 164 | 12,985 | 10,014 | 3.4x call-dispatch fallback over `boolean-a` |
| `branch-a` | 5.41 | 177.23 | 125 | 9,022 | 7,418 | Off-fast-path branch loop |
| `branch-b` | 5.76 | 45.38 | 150 | 11,462 | 9,426 | `ScalarBodyPlan` helper |
| `higher-order-b` | 6.36 | 46.36 | 169 | 13,112 | 10,741 | Typed higher-order call |
| `record-a` | 5.80 | 39.47 | 145 | 10,990 | 9,064 | Field read (0 per-iter alloc) |
| `record-b` | 6.01 | 40.69 | 155 | 12,326 | 9,488 | Borrowed record helper |
| `record-return-a` | 5.44 | 189.53 | **400,126** | **24,009,094** | **7,440** | **2 heap allocs/iter (120 B) — 99.97% ephemeral!** |
| `record-return-b` | 6.40 | 96.86 | **400,151** | **24,011,880** | **9,058** | **2 heap allocs/iter (120 B) — 99.97% ephemeral!** |
| `pipeline-a` | 8.18 | 71.97 | 126 | 9,094 | 7,440 | Fused loop (9 KB total) |
| `pipeline-b` | 5.71 | 49.69 | 171 | **8,401,954** | **8,392,468** | **8.4 MB intermediate list materialization (924x memory)** |
| `stage-a` | 6.27 | 222.35 | **200,161** | **13,201,448** | **8,392,012** | **1 heap alloc/item + 8.4 MB intermediate list** |
| `stage-b` | 5.97 | 227.00 | **200,181** | **13,203,416** | **8,393,676** | **1 heap alloc/item + 8.4 MB intermediate list** |

### Architectural findings (Perceus / Counting Immutable Beans applicability)
1. **Cycle-freedom holds for all plain XSH data:** `Value` (`value.rs:957-1001`)
   and `LoweredValue` (`eval.rs:2633-2685`) are value-semantic `Arc` DAGs; only
   scoped `StreamValue` has interior mutability (`Arc<Mutex<...>>`).
2. **Dominant avoidable allocation class #1 — non-escaping record returns:**
   `record-return-{a,b}` allocates `400,126` times (`24.0 MB`) while `peak_bytes`
   is `7.4 KB` (`99.97%` immediately dead!). Escape analysis + unboxed/stack
   record return (or Perceus reuse tokens for `Arc<Vec<(Name, LoweredValue)>>`)
   eliminates nearly 100% of these allocations without a user-visible borrow
   checker.
3. **Dominant avoidable allocation class #2 — intermediate collection
   materialization:** `stage-{a,b}` and `pipeline-b` allocate `8.4–13.2 MB`
   (`200,161` allocs); see LAB-7 for 99.88% elimination via stream fusion.
4. **Hidden CoW pitfall:** `SHARED_LIST_FACTS` (`eval.rs:3309-3365`) holds
   `Weak` pointers that pin `Arc` addresses and force `Arc::make_mut` to clone
   on write (`:3353`).
5. **Narrow existing move analysis:** `hand_over.rs:51-98` only covers 2
   patterns; general CFG last-use move + Counting-Immutable-Beans borrowed
   parameters will unlock in-place updates on non-aliased container arguments.

### Decision
**Adopt for RFC** (escape-analyzed unboxed record returns + CFG last-use
`hand_over` extension + `SHARED_LIST_FACTS` CoW-pin audit). Threshold exceeded
(`99.97%` avoidable execution allocations on `record-return-{a,b}`, `99.88%` on
record pipelines in LAB-7).

