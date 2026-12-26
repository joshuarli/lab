# XLD fixture with the P0 shared-list prototype (LAB-10)

Recorded 2026-12-25/26 UTC on the shared macOS host (Apple M5 Max arm64,
Docker Desktop linux/arm64, host load ~20-90) inside `xld-lab:89a7affcdcd18ad6`
(Alpine 3.25, no network). xld pin `c6a59fe9fc57c0fefafcb3fb84653f55d077afa4`
with the aarch64 runtime fixture (`dev/runtime-fixture/inputs.tsv`, 1,309
objects, 36,718,024 B, SHA-256 `3fe693c4…`). XSH runtime builds are from the
pinned release commit `be6de066` in the pinned XSH test image
(`oci.17166969.xyz/xsh/test@sha256:b95d844…`, Rust
`1.102.0-nightly (5b7b37aef 2026-11-08)`), `verification` profile
(opt-level 2, no LTO, 64 CGUs), same flags and features; the two source trees
differ in exactly one file (`diff -rq`):

- `base`: unpatched `be6de066`;
- `p0`: `be6de066` + `xsh-p0.patch` (7 added, 2 changed lines in
  `src/runtime/eval/lowered_run/indexed_run/explicit_run.rs`);
- `pinned`: the release pair already in the lab image (`/opt/xsh/xsh`,
  `/opt/xsh/xsht`, SHA-256 `693c4a…`, `a5e320…`).

Patch: freeze lists produced by list comprehensions and list literals with
`lowered_held_value` (SharedList for >=16 elements), so copies on field reads,
element reads and argument passing become Arc clones and mutation stays
copy-on-write. See `xld-perf/p0/README.md`. The isolated XSH branch and draft
upstream PR carry the same patch plus a native test (link below).

Harness: `xld-perf/p0/{measure.sh,probe.sh,tests.sh,summarize.py}`, raw
outputs in `xld-perf/p0/results/`, derived tables `plain.tsv`,
`plain-summary.tsv`, `phases.tsv`, `phase-totals.tsv`, `rs.tsv`, `rows.tsv`.
`measure.sh` copies the objects into the container-local filesystem before
linking (the Docker Desktop bind mount adds multi-second I/O stalls; see the
LAB-9 evidence page).

## 1. Why this change

LAB-9 measured 68.2 GB execution allocation for xld's 36.7 MB input and
attributed 49.76 GB (73%) and 14.26 s self time to `is_dead` (23.35 GB),
`got_relaxation` (17.47 GB) and `section_address` (8.94 GB). These read xld's
`plan.Layout` tables `addresses: List[List[Int?]]` and
`positions: List[List[Int?]]`, built by list comprehensions
(`src/layout/arrange.xsh:264`). The indexed evaluator shares long lists
(`SharedList(Arc<Vec<LoweredValue>>)`) only when `lowered_held_value` is
applied (record/list fields and assignments); comprehension results and final
list literals were returned as owned `Vec`s, so every read deep-cloned the row.

Reduced probe (`xld-perf/p0/repro/row_read_probe.xsh`, xld's row construction
and `is_dead` shape; `xsht runtime-stats`, per call over 2000 iterations):

| Row shape / read | base allocs/call | base B/call | p0 allocs/call | p0 B/call |
| --- | ---: | ---: | ---: | ---: |
| `row_len` 130 rows x 40 sections | 1.00 | 1,280.1 | 0.00 | 0.1 |
| `row_len` 130 rows x 4,000 sections | 1.00 | 128,000.1 | 0.00 | 0.1 |
| `cell` 130 x 4,000 | 1.00 | 128,000.1 | 0.00 | 0.1 |
| `is_dead` 130 x 40 | 3.02 | 2,631.7 | 1.03 | 74.4 |
| `is_dead` 130 x 4,000 | 3.02 | 256,010.3 | 1.03 | 74.4 |

The base per-call bytes equal the row width (4,000 elements x 32 B); p0 is
constant (the `Arc` clone, plus the temporary argument copy in `is_dead`).

## 2. XLD fixture link, paired

Plain runs, alternating order, host load measured around each:
`base-1` 78,483 ms wall / 72,527 ms user / 470.1 MB; `p0-1` 58,313 / 50,360 /
472.3; `p0-2` 52,559 / 48,502 / 471.9; `base-2` 61,090 / 59,001 / 474.3;
`base-3` 56,387 / 53,793 / 471.8; `p0-3` 39,900 / 38,715 / 472.6; `pinned-1`
45,654 / 44,740 / 465.3 (one run). All exit 0.

| Round | base wall / user (ms) | p0 wall / user (ms) | wall delta | user delta |
| --- | --- | --- | ---: | ---: |
| 1 | 78,483 / 72,527 | 58,313 / 50,360 | -25.7% | -30.6% |
| 2 | 61,090 / 59,001 | 52,559 / 48,502 | -14.0% | -17.8% |
| 3 | 56,387 / 53,793 | 39,900 / 38,715 | -29.2% | -28.0% |
| mean | 65,320 / 61,774 | 50,257 / 45,859 | **-23.1%** | **-25.8%** |
| median | 61,090 / 59,001 | 52,559 / 48,502 | -14.0% | -17.8% |

Peak RSS is unchanged: base 470.1 / 474.3 / 471.8 MB (median 471.8), p0 472.3 /
471.9 / 472.6 MB (median 472.3), pinned 465.3 MB. The patch removes transient
copies, not live data structures; it does not lower the ~209-218 MB XSH
preparation peak or the live linker tables.

## 3. Phase CPU

Disposable instrumented xld copy (`xld-perf/probes/instrument.py`) printing
per-boundary CPU ticks, RSS and HWM, 2 runs per variant:

| Phase | base CPU s (mean) | p0 CPU s (mean) | delta |
| --- | ---: | ---: | ---: |
| startup (XSH preparation) | 1.15 | 1.35 | +17.4% (noise) |
| load | 0.11 | 0.17 | +0.06 s |
| select (parse + selection) | 11.67 | 12.07 | +3.5% |
| prepass | 1.31 | 1.08 | -17.5% |
| gc | 1.72 | 1.47 | -14.5% |
| merge (incl ehframe/property) | 4.42 | 4.14 | -6.4% |
| resolve | 1.61 | 1.37 | -15.2% |
| dynamic | 0.60 | 0.59 | -1.7% |
| layout | 0.81 | 0.83 | +2.5% |
| **emit (relocation + serialization)** | **26.23** | **13.22** | **-49.6%** |
| publish | 0.41 | 0.19 | -0.22 s |
| **total CPU** | **50.26** | **36.71** | **-27.0%** |

Run totals: base 49.27 s and 51.25 s CPU, final HWM 473.9 and 471.4 MB; p0
36.81 s and 36.61 s CPU, final HWM 471.5 and 471.3 MB. The saving is confined to
emit, where `is_dead`, `got_relaxation` and `section_address` are called; the
other phases move only within host noise.

## 4. Allocation totals

`xsht runtime-stats --json` with each matched build (output SHA-256
`144645019c49d194…` for all):

| Variant | prep allocs / bytes / peak | execution allocs | execution bytes | execution peak | wall exec s | CPU exec s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| base | 3,949,839 / 1,018,502,116 / 183,797,377 | 74,962,971 | 68,206,935,313 | 391,589,048 | 45.92 | 45.95 |
| p0 | 3,949,839 / 1,018,502,100 / 183,797,367 | 74,367,505 | 16,447,137,777 | 391,687,288 | 37.28 | 37.33 |
| pinned | 3,949,091 / 1,018,467,330 / 183,797,361 | 75,064,657 | 68,209,378,129 | 391,588,928 | 51.09 | 51.10 |

Execution allocation bytes fall **-75.9%** (68.21 GB -> 16.45 GB); allocation
count -0.8% (the remaining allocations are many small values in parse/emit, not
the large copies); tracked peak +0.03% (unchanged). Prep is identical
(14,211,886 live bytes both).

## 5. Correctness

- xld outputs from base, p0 and pinned are byte-identical
  (`plain-*.sha256`, `inst-*.sha256`, `rs-*.sha256`: SHA-256
  `144645019c49d194…`, 6,848,720 B); mold's output is `d13d3ccd…`.
- `compare.xsh` against mold passes for base, p0 and pinned:
  `equivalent semantics: segments 7 sections 37 symbols 8953 entry 2237376`.
- Native execution of the p0 output prints the expected
  `runtime-fixture codecs=… index=107 missing=0` and exits 0.
- Native tests under the p0 `xsht` (`tests-p0-targeted.out`): 12 passed / 0
  failed for `tests/xsh/shared-list-values.xsh` and
  `tests/xsh/generic-comprehension-list-builds.xsh`, including the new
  `tests/xsh/shared-list-values.xsh::test_comprehension_lists_share_until_written`
  (outputs `19`; aliasing/mutation checks for comprehension rows, nested
  records, list literals and procedure-local copies). An earlier ad-hoc run
  adding `typing-generic-comprehensions.xsh`, `scalar-iteration.xsh`,
  `root-binding-publication.xsh`, `negative-index.xsh`,
  `bound-list-arguments.xsh` and `inferred-compound-list-append.xsh` reported
  44 passed, 0 failed.

## 6. Upstream

Draft PR on `laputa-systems/xsh` from branch `exp/lab9-noncopy-reads`
(commit `47f156e9d`, rebased on `master` `0ba341c15`):
https://github.com/laputa-systems/xsh/pull/1669. Not merged; XSH master untouched.

## 7. Limitations

- Host load was high and variable; the paired order keeps the comparison
  fair (p0 faster in every pair and every phase run), and allocation totals
  and phase attribution are load-independent. The absolute times here are
  higher than LAB-9's quieter 43.7 s baseline.
- Plain-round wall deltas scatter (-14% to -29%) because host load moved
  during the batch; the instrumented 4 runs and the 2 runtime-stats runs agree
  on a ~20-28% CPU reduction, and allocation bytes fall 75.9%.
- Peak RSS does not move: P0 targets copying cost, not live representation.
  P1 (typed arrays) and preparation-memory work are the levers for peak RSS.
- The remaining 16.4 GB of execution allocation is concentrated in parse and
  emit (small values, byte slices, field reads) and was not attacked here.

## 8. Follow-ups

- XSH owner review of the draft PR (task decision: do not merge without owner).
- P1 dense typed arrays for `List[List[Int?]]`-style tables to reduce live
  peak (391 MB tracked / 471 MB RSS) and parse/emit allocations.
- XLD captain: fixture x86_64 parameterization landed from LAB-9 patch; run
  `TARGET=x86_64 sh dev/runtime-fixture/run.sh` on threadripper after landing.

## 9. Final PR head on landed xld main (2026-12-26)

PR #1669's final runtime (`97e443534` on XSH master `d3eddeef4`; `9c4d8daeb`
changes only a Rust test assertion) measured paired on xld main `ab69a58`
(packs landed; fixture parameterization present). Base and patched XSH were
built from the two source commits in the pinned `xsh-test:latest` image
(`verification` profile, aarch64-linux-musl), sources differing only in the PR
files; xld-lab `89a7affcdcd18ad6`; aarch64 closure 1,309 objects /
36,718,024 B via `dev/runtime-fixture/prepare.sh` (generated closure matches
`inputs.tsv`); alternating order; `XSH_PREPARED_CACHE=off`; objects copied
container-local. Raw files:
`xld-perf/p0/results/raw-aarch64-final-97e443534/`; harness: `xld-perf/p0/measure-final.sh`.

Plain link (wall/user ms, max RSS MB):

| Round | base | p0 |
| --- | --- | --- |
| 1 | 57,573 / 54,131 / 543.5 | 51,442 / 46,370 / 524.2 |
| 2 | 55,588 / 53,302 / 532.1 | 55,579 / 48,518 / 542.1 |
| 3 | 55,570 / 53,130 / 533.4 | 51,077 / 45,834 / 541.3 |
| median | 55,588 / 53,302 / 533.4 | 51,442 / 46,370 / 541.3 |
| mean | 56,244 / 53,521 | 52,699 / 46,907 (-6.3% / -12.4%) |

Per-pair user deltas: -14.3%, -9.0%, -13.7%.

Instrumented phase CPU (xld phase marks, 2 runs each; `instrument-main.py` for
xld main's restructured `build_report`): total 56.14 and 64.77 s -> 47.38 and
51.29 s (mean 60.46 -> 49.34, -18.4%). Per phase (mean s): startup 2.02 ->
1.79, load 0.50 -> 0.41, select 9.21 -> 8.72, prepass 1.19 -> 1.41, gc 2.52 ->
2.58, merge 12.54 -> 10.82, resolve 0.42 -> 0.41, dynamic 2.63 -> 1.91,
resolve2 0.28 -> 0.18, layout 2.31 -> 2.06, emit 26.76 -> 18.94 (-7.82 s,
-29.2%), stamp/publish flat. Final HWM 531-538 MB on both.

Allocation totals (`xsht runtime-stats`, matched builds):

| Variant | prep allocs / bytes / peak | exec allocs | exec bytes | exec peak | exec wall / CPU s |
| --- | --- | ---: | ---: | ---: | --- |
| base | 6,044,948 / 1,750,113,494 / 387,663,619 | 92,735,324 | 47,690,407,577 | 450,152,100 | 55.69 / 55.48 |
| p0 | 6,044,948 / 1,750,113,464 / 387,663,609 | 92,558,477 | 15,877,607,255 | 450,250,818 | 46.74 / 46.74 |

Changes: exec bytes -66.7% (-31.81 GB); alloc count -0.2%; peak +0.02%
(unchanged); wall -16.1%, CPU -15.7%; prep identical.

Correctness: all 12 output hashes equal (SHA-256 `f6adabb3016114fe...`;
mold `d13d3ccd...`); compare.xsh equivalent vs mold for both builds
(segments 7, sections 37, symbols 8953, entry 2237376); native run stdout
matches.

Host load during the batch was ~40-90 on the shared macOS arm64 host; the
paired order and load-independent allocation/phase numbers carry the result.
The main-branch baseline is ~20 GB lower than `c6a59fe` because the landed
xld packs reduced allocation traffic, so the same ~32 GB saved shows as
-66.7% instead of -75.9%.
