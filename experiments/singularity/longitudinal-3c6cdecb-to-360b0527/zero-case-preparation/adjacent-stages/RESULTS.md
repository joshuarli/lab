# Adjacent Stage2/Stage3 zero-case preparation footprint, 2026-12-27

Additive diagnostic beneath the [zero-case endpoint](../RESULTS.md).
That endpoint compared Stage1/LAB202 directly against Stage3; it omitted
the intervening Stage2. This prospectively distinct diagnostic observes
each adjacent stage on the same empty ordinary workload; it does not
repeat/pool the earlier endpoint or infer growth by cross-epoch RSS
subtraction. Exact landed source anchors:

- S1: 360b0527be7e525e4c0c056a8f73ea79395ca4be (Stage1/LAB202).
- S2: 18c8586fe348d34a1183bdef27f04ad27cf5a70a (Stage2).
- S3: 1cca4cbac9b85f1cc41cf607bbba00cf19aa78cc (Stage3).

All 45 source Git blob identities, byte SHA and size independently verified
against exact remote source and local copied bytes. Same unchanged
measure.xsh driver, same official 4201fdd5 Linux x86-64 musl Crabc runtime
and identical empty JSON source list as earlier diagnostic. Eight fresh
serial processes: first S1→S2 A1/B1/B2/A2, then independently S2→S3
A1/B1/B2/A2. All exit 0, tracking active, exact stdout cases=0 admitted=0
instructions=0 fuel=0 arm=whole plus newline, empty stderr. Ordinary
Lab case compile/cert work zero; unchanged driver preparation, JSON
parsing/control/output still runs. Both S2 pairs separately measured;
their observations are not pooled. No source/VM/authority changes.

## Actual tracked memory intervals

Every tracked memory counter has exact repeatability within both
arms of each independent pair (2% prereg limit). Each increment
is a directly measured adjacent pair; no telescoped percentages.
Construction/controller/execution contexts may overlap; do not
sum peaks or equate cumulative requests to retained bytes.
Execution interval-end tracked live zero in all eight processes.

| Interval / metric | S1 → S2 raw | Absolute change | Relative change | S2 → S3 raw | Absolute change | Relative change |
|---|---:|---:|---:|---:|---:|---:|
| construction / alloc_count | 410,708→438,715 | +28,007 | +6.819% | 438,715→464,211 | +25,496 | +5.812% |
| construction / alloc_bytes | 105,870,488→115,940,383 | +10,069,895 | +9.512% | 115,940,383→122,198,330 | +6,257,947 | +5.398% |
| construction / peak_bytes | 20,187,819→22,121,124 | +1,933,305 | +9.577% | 22,121,124→23,342,635 | +1,221,511 | +5.522% |
| construction / live_bytes | 3,505,043→3,636,072 | +131,029 | +3.738% | 3,636,072→3,720,708 | +84,636 | +2.328% |
| controller / alloc_count | 4→4 | +0 | +0.000% | 4→4 | +0 | +0.000% |
| controller / alloc_bytes | 2,656→2,656 | +0 | +0.000% | 2,656→2,656 | +0 | +0.000% |
| controller / peak_bytes | 3,507,699→3,638,728 | +131,029 | +3.735% | 3,638,728→3,723,364 | +84,636 | +2.326% |
| controller / live_bytes | 3,356,047→3,475,716 | +119,669 | +3.566% | 3,475,716→3,552,076 | +76,360 | +2.197% |
| execution / alloc_count | 948→963 | +15 | +1.582% | 963→969 | +6 | +0.623% |
| execution / alloc_bytes | 220,961→228,465 | +7,504 | +3.396% | 228,465→231,377 | +2,912 | +1.275% |
| execution / peak_bytes | 59,922→62,866 | +2,944 | +4.913% | 62,866→63,218 | +352 | +0.560% |
| execution / live_bytes | 0→0 | +0 | undefined (both zero) | 0→0 | +0 | undefined (both zero) |

Direct Stage2 host construction increment is +28,007 events,
+10,069,895 cumulative bytes, +1,933,305 peak bytes and +131,029
interval-end live bytes. Direct Stage3 increment is +25,496 events,
+6,257,947 cumulative bytes, +1,221,511 peak bytes and +84,636
interval-end live bytes. Both stages contribute to observed growth;
Stage2 has the larger absolute construction increment in this
diagnostic. No particular allocation site, source line, construct
or retained object is identified.

## Actual child max RSS and timing

Separate Linux wait4 maxRSS (KiB): S1→S2 raw ABBA
57,192 / 59,484 / 59,624 / 57,192, conservative +2,432 KiB /
+4.252%, A/A 0%, B/B 0.235%. S2→S3 raw ABBA
59,496 / 61,288 / 60,904 / 59,624, conservative +1,792 KiB /
+3.012%, A/A 0.215%, B/B 0.631%. Both meet prereg 5%
repeatability. All-pair interval changes are retained below.
No subtraction of RSS between independent pairs. This is whole
child maxRSS, not isolated preparation RSS or a retained heap sum.

| Adjacent pair | All-pair maxRSS absolute delta (KiB) | All-pair maxRSS percent range |
|---|---:|---:|
| S1-S2 | +2,292…+2,432 | +4.008…+4.252% |
| S2-S3 | +1,280…+1,792 | +2.147…+3.012% |

Aggregate host steal maximum 1.951% and 1.290% respectively,
both below 5%. Timing qualification remains per independent pair
and metric. Process CPU/wall and run-inclusive counters must meet
5% CPU/10% wall A/A and B/B spreads; prep/execution phase duration
has the same independent threshold. A ? marks an unqualified
actual observation; no speed or slowdown claim from it.

| Pair | Metric | Conservative change | A/A spread | B/B spread | Qualification |
|---|---|---:|---:|---:|---|
| S1-S2 | process_cpu_seconds | +19.891% | 4.008% | 26.099% | ? inconclusive |
| S1-S2 | process_wall_ns | +16.354% | 2.765% | 27.491% | ? inconclusive |
| S1-S2 | cpu_time_ns.run_inclusive | +21.271% | 4.721% | 25.524% | ? inconclusive |
| S1-S2 | wall_time_ns.run_inclusive | +15.965% | 1.626% | 25.540% | ? inconclusive |
| S1-S2 | cpu_time_ns.preparation_inclusive | +22.164% | 5.546% | 25.328% | ? inconclusive |
| S1-S2 | wall_time_ns.preparation_inclusive | +15.849% | 0.869% | 25.428% | ? inconclusive |
| S1-S2 | cpu_time_ns.execution_exclusive | +21.921% | 135.598% | 67.217% | ? inconclusive |
| S1-S2 | wall_time_ns.execution_exclusive | +30.135% | 115.432% | 37.755% | ? inconclusive |
| S2-S3 | process_cpu_seconds | +4.127% | 1.416% | 2.290% | bounded observed |
| S2-S3 | process_wall_ns | +3.590% | 1.414% | 0.643% | bounded observed |
| S2-S3 | cpu_time_ns.run_inclusive | +6.062% | 2.172% | 1.874% | bounded observed |
| S2-S3 | wall_time_ns.run_inclusive | +5.899% | 2.490% | 0.933% | bounded observed |
| S2-S3 | cpu_time_ns.preparation_inclusive | +5.941% | 3.059% | 1.189% | bounded observed |
| S2-S3 | wall_time_ns.preparation_inclusive | +5.938% | 3.056% | 1.189% | bounded observed |
| S2-S3 | cpu_time_ns.execution_exclusive | +195.912% | 155.959% | 83.639% | ? inconclusive |
| S2-S3 | wall_time_ns.execution_exclusive | +98.984% | 61.904% | 18.387% | ? inconclusive |

S1→S2 every duration observation fails its repeatability threshold.
S2→S3 process CPU/wall, run-inclusive CPU/wall and host preparation
CPU/wall pass bounded instrumented repeatability; execution-exclusive
CPU/wall remain noisy and unqualified. These are short empty-driver
shared-cloud observations, not normal workload or product speed
claims. No timing retest or threshold tuning.

## Evidence and boundaries

Frozen INPUTS SHA 1ba00a184cb4c9af13373edda4eefe6e4b16f107c8b8a96f8ec5bd639f94ceb4,
prereg 15309345e91f608b9b02f844e48779489a31f98d96dc983062b7fc7960879efb,
controller aa68579489b01c28d3601e191fa3b7c8d76e23ab5f1d64d9adeda9797cb3d8e3.
All 33 original raw receipt manifest entries exact SHA
eca6f72ebf4c1bdf6c364247066cc7114d70b0e6359763a4c79dcbc4ca29d2e5;
summary a7f7fc4b1ea310dfa8368f54411f4b4ea5b36ea5574bb7a13ff4d11ef0f69d6f.
Independent reviewer verified all eight actual receipts, both timing
and memory decisions and exact 45 source identities; peer report
SHA2fced27203510269261fa15ee1e10a2588f5d4ae47f623e7445a92e3690582c2.
See [reproduction](REPRODUCE.md) and [bundle manifest](BUNDLE.sha256).

Both adjacent stages contribute to increased host construction
footprint even with no ordinary Lab case work. This identifies
the arrival of growth at stage granularity, not a causal source
allocation site, isolated host RSS, retained heap or general native/
product timing. No cross-pair pooling, no compounded percentage,
no optimizer or source/authority/API change.
