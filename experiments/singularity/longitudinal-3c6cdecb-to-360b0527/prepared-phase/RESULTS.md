# Direct source-owned prepared phase attribution, 2026-12-27

Additive follow-up to the [longitudinal endpoint](../RESULTS.md). This is
a separate prospective actual observation of compilation, preparation and
prepared execution, with the same exact A/B epoch as the direct endpoint:
reconstructed LAB186 common A 3c6cdecb6aca12a5df4953a96a2e4d95ab67af91;
landed Stage1/LAB202 B 360b0527be7e525e4c0c056a8f73ea79395ca4be. Both
15-path committed convergence XSH source manifests are exact. Same
official pinned 4201fdd5 Crabc Linux x86-64 musl XSH/xsht and same frozen
WC10, Count32, common-schema34 workloads. Original full schema35 remains
the predecessor semantic control; its intentional one-row Stage1
admission extension is not included in same-work economics.

No public prepared authority or independently reusable execution process
was introduced. Existing source-owned batch API compiles and prepares once
internally and runs four fresh executions, returning only observation
values; test-only driver calls that API with cert mode. The branch for
ordinary source refusal remains included. No production/shared compiler
code changed. All raw BatchResult observations were independently derived
from archived complete Program and four-mode FuelResult rows, including
declared slots, refusal/error fields and repeated cert result/fuel.

## Exact prospective gate

38 actual serial commands completed rc0: two checker calls, 12 full
semantic executions (default and forced outer routes on both A/B),
12 fresh ABBA complete profile observations, 12 separate fresh ABBA
plain runtime-stats observations. All 304 source observations and
1,216 inner repeated results exact independent reference and byte-identical
across four arms. Expected actual direct parent-edge counts:
compile and prepare 10/32/34; prepared run 40/128/136 (includes 24
ordinary refusal results for common34). All direct incoming edges
accounted once, three phase groups disjoint, no nested/double-count
across phase groups or incomplete/dropped/omitted profile. Input
manifest SHA 7bff198c844ab604af7fa445ee0f2549a5226b6709b942c27a1d37889ed0d4bd;
prereg 8dd53f6cf526b7959c5a0c58cb2bd9d5f5f08598293a15fe649aa428008f20df.

## Direct profile-observer observations

Minimum A and maximum B conservative extrema per metric (not one matched
pair across every metric). Signed % change: negative reduction, positive
increase. Profile inclusive_ns is directly attributed inclusive observed
duration of the named function call sites, not uninstrumented function
time, process CPU, an isolated execution-only process, or RSS. Allocation
events/bytes are attributed cumulative allocation requests. All allocation
repeatability passed ≤2% A/A and B/B spreads. Inclusive duration qualifies
only when both A/A and B/B spreads ≤10%, all complete graph gates pass,
and aggregate host steal ≤5%. Maximum observed aggregate host steal
0.88%; Count32 failed duration repeatability in all three phases.
A ? denotes unqualified actual observation, not a speed/slowdown claim.

| Cohort | Phase | Observed duration A→B (ms) | Conservative change | All A/B duration pair changes | Alloc events A→B | Change | Alloc bytes A→B | Change |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| WC10 | compile | 1961.98→615.10 | -68.65% | -70.26…-68.65% | 4,733,811→683,290 | -85.57% | 1,129,472,402→125,459,639 | -88.89% |
| WC10 | prepare_mode | 150.59→159.79 | +6.11% | +5.12…+6.11% | 403,586→450,753 | +11.69% | 28,089,496→29,796,328 | +6.08% |
| WC10 | run_prepared | 579.49→681.60 | +17.62% | +11.14…+17.62% | 1,165,531→1,463,072 | +25.53% | 116,400,728→130,471,456 | +12.09% |
| Count32 | compile | 1386.53→423.93 | -69.42% ? | -73.94…-69.42% | 3,369,375→376,723 | -88.82% | 821,471,340→70,225,927 | -91.45% |
| Count32 | prepare_mode | 70.64→82.37 | +16.60% ? | +1.74…+16.60% | 174,322→201,860 | +15.80% | 13,591,032→15,149,936 | +11.47% |
| Count32 | run_prepared | 43.72→53.16 | +21.59% ? | +3.76…+21.59% | 84,967→106,722 | +25.60% | 10,201,416→12,681,592 | +24.31% |
| Common-schema34 | compile | 2046.28→603.00 | -70.53% | -72.54…-70.53% | 5,020,694→551,359 | -89.02% | 1,225,984,390→107,877,923 | -91.20% |
| Common-schema34 | prepare_mode | 96.08→102.30 | +6.47% | -2.49…+6.47% | 234,789→258,778 | +10.22% | 21,017,352→22,057,096 | +4.95% |
| Common-schema34 | run_prepared | 25.45→26.12 | +2.60% | +0.36…+2.60% | 47,287→55,974 | +18.37% | 5,947,808→6,875,008 | +15.59% |

**Interpretation:** compilation accounts for the major savings, while
every A/B preparation and prepared-run allocation pair increases.
WC10 prepare and run inclusive durations consistently increase
(+5.12…6.11% and +11.14…17.62%); common-schema34 run duration
increases +0.36…2.60%, while **preparation duration overlaps**
(−2.49…+6.47%, not a categorical slowdown). Count32 phase duration
observations are all noisy (B/B 12.40%, 12.65%, 14.15% respectively).
Do not infer preparation/execution savings from whole process savings.

## Separate plain whole repeated-batch context

Actual same driver plain runtime-stats ABBA, with printed batch
observation overhead and repeated four runs included. Execution
interval requests/peak are the whole driver measurement; they are
not the root profile denominator and do not isolate phases.
All allocation repeatability passed. Peak is tracked live bytes during
the execution interval, not RSS.

| Cohort | Alloc events A→B | Change | Alloc bytes A→B | Change | Tracked peak A→B | Change |
|---|---:|---:|---:|---:|---:|---:|
| WC10 | 6,305,684→2,599,611 | -58.77% | 1,274,191,701→285,960,338 | -77.56% | 882,384→955,904 | +8.33% |
| Count32 | 3,632,858→689,641 | -81.02% | 845,871,650→98,686,373 | -88.33% | 609,592→657,552 | +7.87% |
| Common-schema34 | 5,307,202→870,686 | -83.59% | 1,253,080,916→136,967,937 | -89.07% | 832,624→892,936 | +7.24% |

## Independent review and scope

All 38 commands, both exact source/fixture manifests, frozen independent
outputs, all 12 complete direct phase-profile graphs (including absence
of nested phase reach), actual raw tracker observations, source spans,
call counts, and all conservative metric/noise arithmetic were independently
read back by another reviewer. Original summary SHA
c04c11a3c55f8ba893fbf08ead48b2ce21de142614c3f9e97f99e1f1c89f677c,
139-file original receipt manifest SHA
adbec6968950d4fa10575e3efe500503312c0b323ea434ca9cc44d03901a7cbd.
Independent report SHA
726dbe8ee4af43ed0d2210405ba6cc45871e9af00200365e19740a8578c5c9e6.
Archive contains the exact independent review report, script and stdout,
plus frozen prospective primary packet, original manifests, raw measured
outputs and normalized command metadata. Verify the publication
bundle manifest; see [reproduction](REPRODUCE.md).

**Conclusion:** direct observed compile attribution and total repeated
batch allocation substantially improve, but preparation and prepared
run allocation increase. This is ordinary source-owned, instrumented
Lab observer work; no isolated process CPU/RSS, native product
performance, quiet-host, retained heap, hostile-input, deployment or
all-platform claims. No new authority/API, no compiler/source patch,
no extra retry; no compounded endpoint percentages.
