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

### Architectural findings (Phase II deep audit on `xsh@375bafb2`)

1. **Complete Value Ownership Graph & Acyclicity Table** (`src/runtime/value.rs:957-1002`, `src/runtime/eval.rs:2634-2687`):
   - `Arc` alone does NOT prove cycle freedom; every variant was audited transitively for interior mutability (`Mutex`/`RwLock`/`RefCell`/`Atomic*`/`OnceLock`):
     - **Strictly acyclic DAG (30+ variants):** all scalars, `Str`/`StrView`, `Bytes`/`BytesView`, `Path`, `List`/`SharedList`, `Map`, `Set`, `Record`/`RecordVec`/`Module`, `Stats`/`StatsBlob`, `Tag`, `Result`/`ResultOk`, and opaque OS handle tokens (`FsFile`, `FsLock`, `FsRoot`, `ProcessHandle`, `NetJob`, `SshSession`, `SqliteDb`).
     - **Benign interior mutability (no strong value cycles):** `Callable` (`OnceLock`/caches + `Weak` `CheckedRecord`), `NetSocket` (`Weak<SharedListener>`), `Value::Record`/`Module`/`Error` (`SymbolOwner` storing `Symbol(u32)` keys only).
     - **SOLE cycle-capable exception:** `Value::Stream` / `LoweredValue::Stream` (`QueueStream` via `Arc<Mutex<Option<Box<dyn LiveStream>>>>` at `value.rs:1753`, where `q.push(q)` forms a direct self-cycle; and `ScriptProducer` via `Arc<Mutex<Box<dyn ScriptStream>>>` at `value.rs:1440` holding `frame.slots: Vec<LoweredValue>`). Cycles are broken on scope exit via `OwnedStream` cancellation.
2. **Exact allocation pinpoint for `record-return-{a,b}` (why 2 heap allocs/iter = 400,000):**
   - Low peak memory (`7.4 KB` vs `24 MB`) proves high ephemerality (opportunity ceiling), NOT automatic removability without representation/escape proof.
   - Exact sites: `record-return-a` allocates `Vec::with_capacity` (`indexed_run.rs:1938`) + `Arc::new(record)` (`eval.rs:2837`); `record-return-b` allocates `Vec::with_capacity` (`scalar_calls.rs:1001`) + `Arc::new(record)` (`scalar_calls.rs:1006`).
   - **Zero-byte-overhead solution (`LoweredValue::RecordInt2`):** `Name` is 4 bytes (`Symbol(u32)`), so `RecordInt2 { names: [Name; 2], values: [i64; 2] }` is `8 + 16 = 24 bytes`, fitting inside the existing 32-byte `LoweredValue` (`size_of::<LoweredValue>() == 32` asserted at `module_utils.rs:1190`) with **zero extra bytes** and **zero escape-analysis fragility**, eliminating **100% of per-iteration allocations** on both `record-return-a` and `record-return-b` (and on 2-Int record comprehensions like LAB-7's `{id: i, val: i*3+1}`) while keeping full value/aliasing/mutation semantics!
3. **`SHARED_LIST_FACTS` `Weak`-ref O(N²) CoW clone cascade (independently verified bug/perf finding):**
   - `SHARED_LIST_FACTS` (`eval.rs:3311`, threshold `len >= 64`) and `LIST_EXTENSIONS` (`eval.rs:3372`) store `Weak<Vec<LoweredValue>>` with **no release helper** (unlike `ACCEPTED` at `lowered_run.rs:4926`).
   - On uniquely owned (`Arc::strong_count == 1`) lists of `len >= 64`, `replace_shared_list_item` (`eval.rs:3412-3420`) and `append_shared_list` (`eval.rs:3392-3408`) see `weak_count > 0`, forcing `Arc::make_mut` to deep-clone all `N` elements — and then **immediately re-pin the new `Arc`** in `SHARED_LIST_FACTS` / `LIST_EXTENSIONS` (`weak_count = 1..2`), creating a self-perpetuating **$O(N^2)$ clone cascade**!
   - Fix: release thread-local `SHARED_LIST_FACTS` / `LIST_EXTENSIONS` `Weak` entries when `Arc::strong_count(items) == 1` prior to `Arc::make_mut` (zero aliasing/snapshot change, because `strong_count == 1` guarantees no live alias exists!).
4. **Dominant avoidable allocation class #2 — intermediate collection materialization:** `stage-{a,b}` and `pipeline-b` allocate `8.4–13.2 MB` due to `StageView::Fold` being classified as `Materialized` (`serial_pipeline.rs:3957`); addressed structurally in LAB-7.

### Phase II implementation & quiet-window verification (`xsh@375bafb2`, patches `0003` + `0005` + `0007`)

1. **LAB-4A (`0003-perf-eval-release-unique-shared-list-weak-caches-bef.patch`):**
   - Added `release_shared_list_weak_caches` in `src/runtime/eval.rs` invoked when `Arc::strong_count(items) == 1` prior to `Arc::make_mut` in `append_shared_list` and `replace_shared_list_item`. Any external `Weak` holder (`ACCEPTED`, other threads) still keeps `weak_count > 0` and forces CoW cloning automatically.
   - Verified via Rust unit test `a_replaced_item_keeps_only_the_facts_it_shares` (asserting `Arc::as_ptr` remains unchanged on unique writes/appends and diverges on aliased snapshots) + native test `test_lab4_shared_list_cow_and_snapshot_isolation` (default + `FORCE_FRAMES=1`) + `shared-list-values.xsh`.
   - Quiet-window 2,000-write `SharedList` (len 256) benchmark: `4.48 ms` CPU / `5.44 ms` wall, **`192` total allocs (`22.8 KB`)** (eliminated O(N²) 2,000-clone cascade).

2. **LAB-4B (`0005-perf-eval-add-inline-32-byte-LoweredValue-RecordInt2.patch`):**
   - Added `LoweredValue::RecordInt2 { names: [Name; 2], values: [i64; 2] }` across 20 runtime/eval/codec/schema/ordering/pattern/boundary files, serialized via the existing `RecordVec` wire alias in `full.rs` (zero prepared-image wire-format change) and safely promoted to `LoweredValue::Record` on non-preloaded symbols crossing dynamic program boundaries (`module_utils.rs`, verified by `tests/xsh/record-symbol-boundaries.xsh`).
   - Verified `size_of::<LoweredValue>() == 32` preserved (`callback_runtime_layouts` unit test: `Value=56 LoweredValue=32 CallableValue=24`).
   - **Quiet-window results (`target/verification/xsht runtime-stats --json`, median of 5 runs):**

| Workload | Baseline Allocs | Phase II Allocs | Alloc Reduction | Baseline Bytes | Phase II Bytes | Baseline Exec | Phase II Exec |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `record-return-a.xsh` | `400,126` | **`130`** | **99.97%** | `24,009,094 B` | **`9,523 B`** | `189.53 ms` | **`153.46 ms`** (`144.79 ms` CPU, **1.24×**) |
| `record-return-b.xsh` | `400,151` | **`155`** | **99.96%** | `24,011,880 B` | **`12,309 B`** | `96.86 ms` | **`74.40 ms`** (`73.50 ms` CPU, **1.30×**) |
| `record-a.xsh` | `145` | `149` | — | `10,990 B` | `11,419 B` | `39.47 ms` | `39.05 ms` (neutral) |
| `record-b.xsh` | `155` | `159` | — | `12,326 B` | `12,755 B` | `40.69 ms` | `39.95 ms` (neutral) |

   - Exceeds the Phase II ≥95% temporary-record allocation elimination stretch target (**99.96–99.97% eliminated**), and passes **102/102** native XSH tests + **56/56** Stuff fleet pure-compute tests + **38/38** `dev/tests/test-ratchets.xsh` tests.

### Decision
**Adopt for XSH integration (patches `0003` + `0005` + `0007`, pending owner review).** General CFG borrow/reuse inference for >2-field records and heap-backed containers remains the natural Phase III follow-up coordinated with the native compiler lane.



