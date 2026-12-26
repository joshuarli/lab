# P1 dense scalar lists: paired runtime-only xld fixture measurement (aarch64)

Merged XSH PR #1693 (`perf(runtime): store scalar list literals in dense storage`,
merged at master `96ab6516f`; runtime `ee2b34894`, docs `c32310f42`).
Pair: **base** = XSH `2be6974b1` (master before #1693; includes #1669, P0b
#1688, #1686, #1689–#1692) vs **p1** = XSH `c32310f42` (runtime identical to
merged `96ab6516f`; the only later commit, #1695, touches `xsh-archive` and
dev tests, not the runtime). Both built as `verification` profile
(`--target aarch64-unknown-linux-musl`, `xsh -p xsht`) in the pinned
`xsh-test:latest` image; xld tree `f64114f` unchanged (no xld-side API
adoption), aarch64 closure 1,309 objects / 36,718,024 B verified against
`dev/runtime-fixture/inputs.tsv`; runs inside `xld-lab:89a7affcdcd18ad6`
(`--network none --pids-limit 4096 --memory 16g`, container-local object
copy); `XSH_PREPARED_CACHE=off`; alternating order; host sentry (Apple M5 Max,
48 GiB, shared; load 2.5–4.7 during the batch).

Binary SHA-256 (`SHA256SUMS`):
- xsh-base `1d583c1f1b12a190a329d58f85855dfaede9b3669256973ce76d1400e44d327a` (60,042,816 B)
- xsh-p1   `94eabcf590c570f788be12ff10e310a2bc8909605ae3464403301ec67b458c8d` (60,065,792 B)
- xsht-base `d7b8d47d59587fcfafcf8c049afe96d026e253375936178cdd9e0b6f9bc7f400` (68,006,744 B)
- xsht-p1   `30c4d072e85713a853ec3d60ec28e7f3943ab294847b2f7dd1adc76b0e2447e3` (68,050,104 B)

Harness: `results/raw-aarch64-fixture/measure.sh` (derived from `xld-perf/p0/measure-final.sh`).
Raw outputs: all files in `results/raw-aarch64-fixture/` (`plain-*`, `inst-*`,
`rs-*`, `compare-mold-*`, `run-*`, `load-*`, `build-*.log`, `SHA256SUMS`).

## Deterministic results (the evidence)

| Metric | base | p1 | delta |
| --- | ---: | ---: | ---: |
| exec alloc bytes (`xsht runtime-stats`) | 14,994,764,453 | 14,998,283,729 | +3,519,276 (+0.02%) |
| exec alloc count | 72,651,461 | 72,541,814 | −109,647 (−0.15%) |
| exec peak bytes | 452,045,456 | 448,516,638 | −3,528,818 (−0.78%) |
| prep alloc bytes / count | 1,755,592,596 / 6,083,067 | 1,755,592,566 / 6,083,067 | identical |
| plain max RSS median (3 rounds) | 538.6 MB | 534.7 MB | −3.9 MB (−0.7%) |
| instrumented HWM (2 rounds) | 516.4 / 510.7 MB | 512.2 / 507.3 MB | −4.2 / −3.4 MB |
| output SHA-256 (12/12 runs) | `f6adabb3…` | `f6adabb3…` | identical |
| mold SHA-256 / compare | `d13d3ccd…` | equivalent vs mold | ok |

Dense storage is active in both the macOS and this Linux `xsht-p1` binary: on
the rows probe (`tests/fixtures` shape: 10k × 40 `List[Int?]` cells) inside the
same image, peak 23,113,256 → 8,070,232 B (2.86×), alloc 43,596,657 →
28,793,609 B (1.51×).

## Timing (noisy; not gated)

Plain rounds (wall/user ms, max RSS MB), alternating order base1,p1_1,p1_2,
base2,base3,p1_3:

| Round | base | p1 |
| --- | --- | --- |
| 1 | 86,221 / 83,015 / 543.7 | 90,939 / 86,750 / 531.0 |
| 2 | 102,828 / 98,415 / 538.6 | 96,160 / 78,289 / 536.2 |
| 3 | 86,929 / 72,988 / 537.2 | 115,046 / 95,727 / 534.7 |
| median | 86,929 / 83,015 / 538.6 | 96,160 / 86,750 / 534.7 |

Per-pair user deltas: +4.5%, −20.5%, +31.1% — shared-host load scatter (load
2.5–4.7) swamps any timing effect. Instrumented phase CPU totals: base 91.85,
101.38 s; p1 86.51, 119.82 s — likewise noise. Phase RSS deltas are the real
signal and agree with peak: p1 is 3–5 MB lower from `layout` onward
(layout 495.8 → 489.4 MB, relocate 497.5 → 492.6 MB, emit 516.7 → 512.3 MB).

## Interpretation

Runtime-only P1 on the unmodified xld fixture is a small, consistent memory
improvement (peak −3.5 MB, −0.78%; alloc bytes flat +0.02%; count −0.15%;
outputs identical; prep identical), not the 4× seen on the reduced kernels.
xld's dense-eligible tables are its `addresses`/`positions` layout tables of
47,308 `Int?` cells each (about 190k cells over all `List[List[Int?/Int]]`
tables), which at 32 B/cell is ~3 MB live — matching the measured saving — and
are created in `attempt()` per layout iteration. The 452 MB peak is dominated
by records, symbols, relocations and emit buffers that dense scalar lists do
not cover. The 4× reduced-kernel win applies where scalar lists are large
(1M-element tables); the real xld gain needs xld-side adoption of the P2/P3
byte APIs (relocate) and dense-aware table shapes, not runtime-only P1.
