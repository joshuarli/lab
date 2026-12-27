# Longitudinal common-compiler endpoint, 2026-12-27

Direct comparison of the **reconstructed LAB186 common compiler** at
3c6cdecb6aca12a5df4953a96a2e4d95ab67af91 (A) versus exact landed
post-Stage1/LAB202 compiler at 360b0527be7e525e4c0c056a8f73ea79395ca4be
(B). Both sets of all 15 committed convergence XSH Git blobs
independently match their anchored remote trees. A is the exact
reconstructed common source used for LAB186, not the earlier
coordinator's unavailable private baseline. This is direct endpoint
economics, not multiplied isolated improvements.

## Scope and reproducibility

Official Linux x86-64 musl Crabc XSH release
4201fdd5ccafb958839a81aa25558a671ed31d9c in both arms; exact SHA256:
xsh 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d;
xsht 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Same immutable measure.xsh and fuel_compare.xsh, identical frozen
WC10 (10 admitted), Count32 (32 admitted) and explicitly derived
common-schema34 (28 admitted). One already authorized Stage1 scope
change is present in original schema35: scope-nested-type, source SHA
e8ce6add9d84e2114089131bccdc599936ed187fb4190f7105765461ebaa9692.
A intentionally refuses it with record-fields; B admits unchanged
source and returns scalar 1 with fuel4094; both pinned production routes
also return 1. Original full schema35 remains a semantic control, never
removed from historical acceptance. For **same-work endpoint economics
only**, the prospectively frozen schema34 drops that one named row,
keeps every other row identical as JSON object/order, and does not claim
a cumulative original-schema35 comparison. Derived JSON SHA
ef0ab80909e075d2a0d82108d9741cecaa07dd7a650b39591fd424b6a63458c7.

The direct allocation endpoint ran four checker commands, 16 selected
actual full Program + four mode result/fuel executions (84 cases × four
outer-route/arm combinations = 336), and 12 whole-workload ABBA
runtime-stats observations. All commands passed. In B only the named
scope row differs, with exact archived Stage1 positive Program/result/fuel;
all other raw rows match A and archived source reference. No held-out
or broad production semantics claim.

## Direct same-work allocation endpoint

Fresh A1/B1/B2/A2 every cohort. Table reports conservative extrema
minimum A and maximum B, each metric separately; operands may come
from different repeat arms. Requested bytes/count are the execution
interval's cumulative allocation requests for the whole measured Lab
workload (compile + same cert execution), not retained memory, RSS,
or CPU. Peak is tracked execution live bytes. All A/A byte/count
spreads ≤0.00330%, below the registered 2% cap. All execution end live
bytes are zero.

| Cohort | Requested bytes A→B | Reduction | Allocation events A→B | Reduction | Tracked peak bytes A→B | Change |
|---|---:|---:|---:|---:|---:|---:|
| WC10 | 1,186,869,772→188,122,705 | −84.15% | 5,431,147→1,501,929 | −72.35% | 918,692→989,372 | +7.69% |
| Count32 | 837,877,923→88,893,734 | −89.39% | 3,567,502→607,916 | −82.96% | 551,924→597,148 | +8.19% |
| Common-schema34 | 1,248,421,236→131,632,961 | −89.46% | 5,270,401→827,223 | −84.30% | 791,420→854,412 | +7.96% |

Whole aggregates identical in each arm (cases/admitted/instructions/fuel):
WC10 10/10/2430/23297; Count32 32/32/896/130176; common-schema34
34/28/1007/138802. First two also match original archived aggregates.
Peak increase is an explicit tradeoff.

## Separate prospective timing/RSS extension

Distinct frozen controller and gate, fresh ABBA for compile-only and
compile+cert whole every cohort: 24 actual instrumented xsht runtime-stats
subprocesses, no retry. Linux parent monotonic wall includes process
start/join (~2 ms polling), wait4 user+system CPU is actual process CPU,
wait4 ru_maxrss is measured process max RSS in KiB. Not bare native
Lab timing, quiet-host timing or a retroactive inference from previous
allocation-only receipts.

CPU and wall qualified independently: A/A and B/B ≤5% CPU spread or
≤10% wall spread in process total and corresponding run-inclusive
counter, every arm aggregate host CPU steal ≤5%. All exact outputs and
allocation repeatability pass. Maximum observed aggregate steal 1.521%;
host snapshots record load, CPU ticks, memory availability and available
pressure; cgroup metrics absent (not fabricated zero). Entries marked
? failed the registered repeatability gate and are observations only.

| Cohort | Workload | CPU A→B (s) | CPU reduction | Wall A→B (s) | Wall reduction | Max RSS A→B (KiB) | RSS change |
|---|---|---:|---:|---:|---:|---:|---:|
| WC10 | compile | 2.055→0.770 | −62.56% | 2.067→0.770 | −62.74% | 50,460→53,916 | +6.85% |
| WC10 | whole | 2.228→1.050 | −52.88% | 2.236→1.056 | −52.75% | 50,332→53,660 | +6.61% |
| Count32 | compile | 1.465→0.590 | −59.75% ? | 1.469→0.584 | −60.23% ? | 50,588→53,660 | +6.07% |
| Count32 | whole | 1.579→0.648 | −58.94% ? | 1.584→0.646 | −59.22% | 50,588→53,532 | +5.82% |
| Common-schema34 | compile | 2.062→0.744 | −63.93% ? | 2.067→0.743 | −64.04% | 50,716→53,788 | +6.06% |
| Common-schema34 | whole | 2.148→0.855 | −60.20% | 2.160→0.854 | −60.44% | 50,460→53,916 | +6.85% |

Count32 compile failed both noise gates (B/B CPU 20.96%, wall 20.28%);
Count32 whole CPU narrowly failed its 5% gate (B/B 5.03%); common-schema34
compile CPU failed A/A 6.49%. Other listed total CPU/wall metrics pass
these scoped gates. Do not waive noisy measurements based on favorable
direction.

### Fresh allocation and live peak during timing extension

Separate actual accounting confirms the earlier endpoint. Execution
phase cumulative requests are total events/bytes for each measured
workload, not live/retained bytes. Raw phase stats also preserve
construction/controller/worker counts and bytes; no unsupported sums
across potentially overlapping attribution or peaks.

| Cohort | Workload | Requested bytes A→B | Reduction | Events A→B | Reduction | Tracked peak bytes A→B | Change |
|---|---|---:|---:|---:|---:|---:|---:|
| WC10 | compile | 1,129,608,769→125,593,974 | −88.88% | 4,735,309→684,744 | −85.54% | 829,524→896,660 | +8.09% |
| WC10 | whole | 1,186,873,523→188,125,880 | −84.15% | 5,431,303→1,502,061 | −72.34% | 918,692→989,372 | +7.69% |
| Count32 | compile | 821,665,333→70,397,160 | −91.43% | 3,371,208→378,362 | −88.78% | 459,996→500,244 | +8.75% |
| Count32 | whole | 837,877,330→88,893,741 | −89.39% | 3,567,477→607,916 | −82.96% | 551,884→597,148 | +8.20% |
| Common-schema34 | compile | 1,225,811,502→107,724,403 | −91.21% | 5,022,846→553,278 | −88.98% | 685,220→743,988 | +8.58% |
| Common-schema34 | whole | 1,248,421,123→131,632,968 | −89.46% | 5,270,396→827,223 | −84.30% | 791,572→854,412 | +7.94% |

### Preparation versus execution

Unchanged driver performs compilation in both workloads; whole also calls
the same certificate execution. Compile-only measures actual driver
compile workload and loop/accounting, not isolated pure compiler function
time. Host runtime-stats preparation_inclusive measures host XSH driver
setup/check/lowering, not internal Lab compile. execution_exclusive
measures driver running interval (Lab compile with/without cert), not
isolated certificate execution. These raw phase observations are not
individually qualified quiet-host measurements.

| Cohort | Workload | Host prep CPU A→B (ms) | Host prep wall A→B (ms) | Driver execution CPU A→B (ms) | Driver execution wall A→B (ms) |
|---|---|---:|---:|---:|---:|
| WC10 | compile | 131.8→185.3 | 131.8→189.3 | 1919.7→595.2 | 1926.7→591.5 |
| WC10 | whole | 108.7→123.0 | 108.8→123.1 | 2095.6→920.2 | 2099.2→924.0 |
| Count32 | compile | 114.6→139.1 | 114.7→139.1 | 1346.1→445.2 | 1347.6→435.8 |
| Count32 | whole | 102.3→155.4 | 102.5→155.5 | 1420.9→488.3 | 1422.3→483.6 |
| Common-schema34 | compile | 106.2→147.3 | 106.2→147.5 | 1952.1→592.1 | 1955.9→589.0 |
| Common-schema34 | whole | 106.3→159.5 | 106.3→159.6 | 2037.0→720.2 | 2045.4→714.9 |

The two whole/compile measurements are independently matched A/B
processes. Difference is at most an added-work estimate, not isolated
execution-only measurement; this report does not subtract unpaired
extrema or label a noisy difference as qualified. True prepared-program
execution requires separate registered execution-only driver.

## Evidence and scope

Two endpoint packets were independently audited against exact remote
source identities, input manifests, raw stdout/stderr/status,
runtime-stats JSON and actual OS usage counters. Allocation endpoint
summary SHA256 1de90674218d472e6677a94d7ffc8b0d4599c16daa13218b16d583742ee61079.
Timing extension summary SHA256 a80e3381167b48e209caf3dbe1b350e97b7b18034b925d35916884ed3eb1c953.
See [reproduction](REPRODUCE.md) and [bundle manifest](BUNDLE.sha256).
Archive stores frozen source/fixture bytes, both preregistered
controllers, scope reference, raw receipts and summaries. Only absolute
workspace paths in command receipt metadata are normalized. Published
manifest covers the exact normalized bundle; original packet receipt
manifests remain as provenance.

**Conclusion:** common-scope allocation requests and bytes are dramatically
lower. Repeatable instrumented timing improves in qualified comparisons,
but tracked peak and measured subprocess max RSS both increase. This is
a longitudinal Lab experiment on one exact release and three frozen
cohorts in a shared Linux cloud, not native product performance,
all-platform, deployment, retained heap or quiet-host qualification.
No scope-expanded schema35 economy claim and no compounded percentages.
