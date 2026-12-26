# LAB-10: Does sharing comprehension- and literal-built lists in the XSH evaluator remove the dominant XLD fixture cost?
Status: completed
Priority: P2 (assumed)
Effort: M

## Summary
Implement the LAB-9 P0 proposal as a minimal, isolated XSH runtime prototype:
lists built by list comprehensions and list literals become copy-on-write
shared lists (`LoweredValue::SharedList`) at construction instead of plain
owned vectors, so field reads, element reads and argument passing clone an
`Arc` and mutation copies only when shared. Measure the effect on the XLD
runtime-fixture link against the unpatched pinned XSH runtime built from the
same source revision and toolchain, on the same host, paired. Receiving
owners: XSH runtime owner (upstream patch), XLD campaign owner (fixture and
timing-hook follow-up). Evidence:
[2026-12-25-xld-p0-prototype](../lab/evidence/refresh/2026-12-25-xld-p0-prototype.md);
patch, harness and raw results: `xld-perf/p0/`.

## Motivation
- LAB-9 ([record](LAB-9-xld-substrate.md),
  [evidence](../lab/evidence/refresh/2026-12-25-xld-substrate.md)) attributed
  49.76 GB of xld's 68.2 GB execution allocation (73%) and 14.26 s self time
  on aarch64 to three leaf functions (`is_dead`, `got_relaxation`,
  `section_address`) that read nested `List[List[Int?]]` rows of xld's
  `plan.Layout` (100 KB/call for `is_dead`).
- The XSH indexed evaluator already has `LoweredValue::SharedList(Arc<Vec<LoweredValue>>)`
  with copy-on-write mutation (`store_list_item`, `Arc::make_mut`) and
  `lowered_held_value` freezes lists of 16+ elements when they enter a record,
  list element or assignment. But comprehensions and final list literals
  returned plain `Vec` lists, so xld's `[[null for _ in sections] for _ in
  objects]` rows stayed unshared and every read deep-cloned the row.
- Principal decision (2026-12-25): start a bounded prototype lane for LAB-9
  P0 (non-copying aggregate reads/calls), isolated branch, no merge to xsh
  master, prove the xld-level effect, prepare an upstream PR/proposal.

## Design
- **Hypothesis and disproof.** H1: freezing comprehension and literal list
  results at construction removes most of the 100 KB/call row clones and
  enough of the leaf cost to lower xld fixture wall/CPU time, allocation bytes
  and peak RSS while outputs stay byte-identical. Disproved if the xld fixture
  time or allocation totals move little, if output bytes change, or if native
  tests regress.
- **Scope and non-goals.** One small change in
  `src/runtime/eval/lowered_run/indexed_run/explicit_run.rs` plus a native
  test (`tests/xsh/shared-list-values.xsh`). No new value variant, no typed
  arrays (P1), no linker changes, no xld changes, no PGO or flags change.
  XSH master is not modified; an upstream draft PR carries the patch and
  measurements.
- **Inputs.** xld `c6a59fe9ffc57c0fefafcb3fb84653f55d077afa4`; aarch64 fixture
  manifest `dev/runtime-fixture/inputs.tsv` SHA-256 `3fe693c4…` (1,309
  objects, 36,718,024 B); XSH pinned release `be6de066` and current master
  rebased commit; `xld-lab:89a7affcdcd18ad6` (Alpine 3.25, mold
  `39481987…`, pinned xsh/xsht pair be6de066); XSH builds from pinned
  `be6de066` in `oci.17166969.xyz/xsh/test@sha256:b95d844…` with the pinned
  Rust nightly `1.102.0-nightly (5b7b37aef 2026-11-08)`, `verification`
  profile (opt-level 2, no LTO, 64 CGUs), same flags and features for base
  and patched builds; only `xsh-p0.patch` differs.
- **Method.**
  1. Reduced probe (`xld-perf/p0/repro/row_read_probe.xsh`): xld's
     comprehension-built rows and `is_dead` shape under both runtimes
     (`xsht runtime-stats`), to isolate the change from xld noise.
  2. Paired xld fixture link in one container, alternating order, 3 plain
     runs per variant (`time.measure` wall/user/system and `max_rss_bytes`),
     2 instrumented phase-mark runs (disposable instrumented xld copy),
     1 `xsht runtime-stats` run per variant for allocation totals, semantic
     `compare.xsh` against mold and native execution of each output.
     Variants: `base` (unpatched XSH built from `be6de066`), `p0` (patched XSH
     from the same `be6de066` tree), `pinned` (`/opt/xsh` release pair).
  3. Correctness: native XSH tests under the patched `xsht`
     (`tests/xsh/shared-list-values.xsh`, comprehension/list/record suites and
     the full `tests/xsh` suite where the pinned-revision binary can run it).
- **Must hold.** xld outputs byte-identical to mold and to the base build;
  `compare.xsh` equivalence and expected run stdout; no container network;
  xld repository untouched.
- **Budget and stops.** CPU only, zero model spend; bounded runs; stop when
  the paired numbers, correctness checks and upstream draft PR exist.
- **Decision rule.** Adopt for upstream review if fixture allocations and
  CPU/wall drop materially with byte-identical outputs and passing tests;
  reject or refine if not.

## Alternatives considered
- A new value representation for typed arrays (P1): larger surface across
  schema, image serialization and verification; not cheap, deferred.
- Changing xld's layout to construct rows with `+=` or to flatten the tables:
  masks generic substrate cost with a linker workaround; out of scope.
- Changing the evaluator to borrow slots for field/index reads without
  construction freezing: broader call-path change; the existing SharedList
  mechanism is already tested for copy-on-write semantics and is the minimal
  step.

## Open questions
None blocking. Remaining allocation sites after this change are recorded in
the evidence page for a follow-up (emit-phase slices/fields and parse
records).

## Decision
**Adopt for upstream XSH review through draft PR https://github.com/laputa-systems/xsh/pull/1669
(commit `47f156e9d` on `exp/lab9-noncopy-reads`); do not merge without the XSH
owner. No xld change was made.**

Measured outcome (evidence page §1-§5; raw files `xld-perf/p0/results/`):

- Reduced probe: a 4,000-section comprehension row read drops from 128,000
  B/call to 0.1 B/call; `is_dead` from 256,010 B / 3.02 allocations per call
  to 74.4 B / 1.03 allocations.
- Paired xld fixture link (3 alternating rounds, base and p0 XSH from the same
  pinned `be6de066` source, one file different): wall **-14.0% to -29.2%** per
  pair (mean **-23.1%**, 65,320 -> 50,257 ms), user CPU **-17.8% to -30.6%**
  per pair (mean **-25.8%**, 61,774 -> 45,859 ms).
- Instrumented phase CPU (2 runs each): total **-27.0%** (50.26 -> 36.71 s),
  all of it in emit (26.23 -> 13.22 s, **-49.6%**); other phases within noise.
- Allocation totals (`xsht runtime-stats`): execution allocation bytes
  **-75.9%** (68,206,935,313 -> 16,447,137,777 B); count -0.8%; tracked peak
  unchanged (391.59 -> 391.69 MB).
- Peak RSS unchanged (median 471.8 -> 472.3 MB): P0 removes transient copies,
  not live structures; peak reduction needs P1 typed arrays and preparation
  memory work.
- Correctness: xld outputs byte-identical across base/p0/pinned (SHA-256
  `144645019c49d194...`), `compare.xsh` equivalent vs mold, native run output
  matches, 12 targeted native tests pass in the recorded run (44 in an earlier 8-file
  ad-hoc run, 0 failed) with the patched runtime.

Limitations: shared-host load varied (paired ordering and load-independent
allocations/phase attribution carry the result); no xld-level prototype for
P1; remaining 16.4 GB of execution allocation is in parse/emit small values
and byte slices. Reopen when the XSH owner reviews the PR or when P1 is
prototyped.

### Addendum (2026-12-26): final PR #1669 runtime measured on rebased head

The XSH captain folded the two follow-up fixes from the independent review
(inline list-literal freezing and record-update replacement freezing) and its
hardening into the PR branch, rebased on XSH master `d3eddeef4`
(`exp/lab9-noncopy-reads` `97e443534`, test-only amend `9c4d8daeb`; runtime
sources identical). Paired xld fixture link on the landed xld main `ab69a58`
(aarch64 closure, base = XSH master `d3eddeef4` built verification-profile in
the pinned `xsh-test:latest` image, p0 = `97e443534` built identically;
alternating rounds, `XSH_PREPARED_CACHE=off`, container-local objects; evidence
`lab/evidence/refresh/2026-12-25-xld-p0-prototype.md` §9, raw files
`xld-perf/p0/results/raw-aarch64-final-97e443534/`, harness
`xld-perf/p0/measure-final.sh`):

- Outputs byte-identical for all 12 runs (SHA-256 `f6adabb3016114fe...`),
  `compare.xsh` equivalent vs mold both builds, native run stdout matches.
- Plain (3 runs): wall median 55,588 -> 51,442 ms (-7.5%; mean -6.3%), user
  median 53,302 -> 46,370 ms (-13.0%; mean -12.4%); peak RSS median
  533.4 -> 541.3 MB (unchanged/noise).
- Instrumented phase CPU (2 runs): total 60.46 -> 49.34 s (-18.4%); emit
  26.76 -> 18.94 s (-29.2%, -7.82 s), merge 12.54 -> 10.82 s (-1.71 s),
  dynamic 2.63 -> 1.91 s; others within noise.
- Allocation totals: execution bytes 47,690,407,577 -> 15,877,607,255
  (-66.7%, ~31.8 GB); count 92,735,324 -> 92,558,477 (-0.2%); tracked peak
  450.15 -> 450.25 MB (unchanged); preparation identical.
- Main `ab69a58` has a ~20 GB lower baseline than `c6a59fe` after the landed
  xld packs, so the same ~32 GB removed reads -66.7% rather than -75.9%;
  emit stays the largest phase (18.9 s), merge second (10.8 s).
- Local changed-path gate on the pre-rebase head passed every case
  (test-runtime 180/180, runtime-unit 2230, runner-unit 30, trace-unit 4,
  net-unit 72, net-explicit-dns 1, graviola-cpu 2, lowering-coverage 31);
  the only repeated red was the load-sensitive 3 s ready timeout in
  `runtime::process::active_networking_does_not_block_process_spawn_boundaries`,
  which passes standalone in 2.35 s and is unrelated to the patch.
