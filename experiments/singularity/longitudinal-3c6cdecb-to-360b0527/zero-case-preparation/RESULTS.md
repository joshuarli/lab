# Zero-case host preparation footprint, 2026-12-27

Additive diagnostic to the [longitudinal endpoint](../RESULTS.md) and
[prepared-phase attribution](../prepared-phase/RESULTS.md). Distinct
same-work comparison, not a source optimization, no new research ID.
Exact prior endpoint A 360b0527be7e525e4c0c056a8f73ea79395ca4be against
landed Stage3 B 1cca4cbac9b85f1cc41cf607bbba00cf19aa78cc. Both 15-path
convergence source manifests independently verified by Git blob, byte
SHA and size. Same unchanged measure.xsh driver, exact pinned official
4201fdd5 Linux x86-64 musl Crabc runtime. No compiler, VM, interface
or source edits.

The earlier actual endpoint showed a tracked memory peak and process
RSS increase along with lower cumulative allocation traffic. Here the
sole workload is the prospectively frozen empty ordinary JSON list,
with identical whole driver in both arms. All four actual serialized
A1/B1/B2/A2 subprocesses exit 0, tracking active, identical stdout
cases=0 admitted=0 instructions=0 fuel=0 arm=whole plus newline,
empty stderr, exact source/output/stats hashes. No ordinary Lab case
compilation or certificate execution; the existing driver still parses
the empty input, runs control/loop, and prints. The measured host runtime
preparation constructs the driver and its dependency graph as usual.
This is not an isolated host preparation process RSS measurement.

## Actual tracked memory intervals

All cumulative and tracked live/peak counters repeat exactly within
both arms, clearing the 2% repeatability gate. Table shows raw values
and signed change; absolute differences separately reported.
The construction, controller and execution tracking intervals are
distinct contexts with potentially overlapping retained bytes;
do not sum them. Execution end live zero is not a general retained
heap or process RSS observation.

| Interval / metric | A1=A2 | B1=B2 | Absolute change | Relative change |
|---|---:|---:|---:|---:|
| Construction alloc events | 410,708 | 464,211 | +53,503 | +13.027% |
| Construction cumulative bytes | 105,857,426 | 122,184,950 | +16,327,524 | +15.424% |
| Construction tracked peak bytes | 20,185,847 | 23,340,631 | +3,154,784 | +15.629% |
| Construction interval-end live bytes | 3,503,428 | 3,719,061 | +215,633 | +6.155% |
| Controller alloc events | 4 | 4 | 0 | 0% |
| Controller cumulative bytes | 2,656 | 2,656 | 0 | 0% |
| Controller tracked peak bytes | 3,506,084 | 3,721,717 | +215,633 | +6.150% |
| Controller interval-end live bytes | 3,354,623 | 3,550,620 | +195,997 | +5.843% |
| Execution alloc events | 948 | 969 | +21 | +2.215% |
| Execution cumulative bytes | 220,273 | 230,689 | +10,416 | +4.729% |
| Execution tracked peak bytes | 59,374 | 62,670 | +3,296 | +5.551% |
| Execution interval-end live bytes | 0 | 0 | 0 | undefined (both zero) |

Host construction growth persists even without ordinary Lab workload
execution. This separates actual host preparation accounting from
Lab case compile/cert costs, but does not attribute the change to a
specific source line, allocation site, or retained object.

## Separate actual process peak RSS and timing holds

Linux wait4 actual whole-child max RSS (KiB), ABBA order:
55,432 / 59,400 / 59,144 / 55,304. A/A 0.231%, B/B 0.433%,
both below the registered 5% repeatability bound. All-pair increase
3,712–4,096 KiB (+6.70–7.41%); conservative minimum A versus
maximum B +4,096 KiB / +7.406%. This is actual instrumented child
max RSS, not isolated host prep RSS, retained heap, or a sum of
tracked interval peaks. Relative change is within this new matched
trial, not a difference of earlier cross-epoch RSS observations.

Aggregate host steal from actual ticks is 0 / 1.156 / 0.654 /
0.787%, all below 5%. Host load/pressure and available counters
retained. Despite this, **all timing metrics are unqualified**:
the actual process CPU/wall and host phase observations exceeded
preregistered repeatability gates. No timing trend or performance
improvement/regression is established.

| Timing observation | A/A spread | B/B spread | Gate | Qualification |
|---|---:|---:|---:|---|
| Process CPU | 37.269% | 15.655% | 5% | inconclusive |
| Process wall | 36.754% | 12.302% | 10% | inconclusive |
| Run-inclusive CPU | 39.483% | 16.838% | 5% | inconclusive |
| Run-inclusive wall | 39.364% | 13.444% | 10% | inconclusive |
| Preparation CPU | 39.775% | 17.215% | 5% | inconclusive |
| Preparation wall | 39.768% | 13.701% | 10% | inconclusive |
| Execution CPU | 0.515% | 36.321% | 5% | inconclusive |
| Execution wall | 2.974% | 14.001% | 10% | inconclusive |

## Provenance and conclusion

Prospective INPUTS SHA256
5f656f9970c06acc0ce1e36cdd9de4a3788219422b2fea06f6284cfdeed179d4,
prereg b31f8b8103587bb0684845f511268f1cd93abc8507b7d74a7ffde6214080b4da,
controller d291c21a95b57f88d91824fe5017bccc5ee895492407edcd1faa37591d94ce80.
Raw 17-file receipt manifest SHA
36a3159afedc4466a4534a3048ef148fd5f84202efdff66eb046ebb3f1e64651,
actual summary SHA e9a93ff199319749c81cb8bb3201de62dc294450140e1664bd412f21db481788.
Independent readback verified all four receipts, both exact source
manifests and driver, raw wait4/stat fields, all signed ranges and
repeatability decisions; peer report SHA
1d53bac9cfce212d3e845a56935fdd8d51dd370c8936d85346596f3c7a81a513.
See [reproduction](REPRODUCE.md) and [bundle manifest](BUNDLE.sha256).

**Bounded result:** Stage3 increases measured host construction traffic
and live/peak tracked footprint and actual whole-child max RSS even
when the ordinary Lab workload is empty. No retries, no source
optimizer, no isolated prep RSS or retained heap estimate, no timing,
causal allocation-site, native product or platform claim.
