# Fresh direct cumulative endpoint through Stage 3

**Disposition: exact selected semantics and allocation accounting pass;
mixed shared-cloud timing qualification; peak and RSS regression.**
This is a new direct measurement from the reconstructed LAB186 common
baseline `3c6cdecb6aca12a5df4953a96a2e4d95ab67af91` (same A as #214)
to actual landed Stage 3 #217
`1cca4cbac9b85f1cc41cf607bbba00cf19aa78cc`, not cumulative arithmetic
from isolated experiments or a claim about a previously unavailable
private baseline. The earlier #214 evidence remains unchanged.

The preview preregistration was frozen before any execution. Exact
landed identity was independently checked: 15 common modules, six tracked
drivers/fixtures, and the previously qualified Stage 3 receipt archive
all match the frozen candidate. The archive contains the prospective
preregistration, source/input hashes, actual landed identities, frozen
oracles, complete raw outputs and stats, and all 44 process receipts.
Only workspace path prefixes in receipt metadata are normalized; original
hashes and per-file mapping are retained. Actual controller exit 0.
Independent peer readback passed all 24 wait4/stat/aggregate observations,
336 semantic rows, 564 prior archive entries, 30 local A/B Git blobs and
landed identity.

## Semantic scope and work

Four actual checker invocations (two driver programs × two endpoints)
passed. Sixteen actual semantic executions over 84 selected sources ×
two endpoints × two outer routes produced 336 complete Program and
four-mode result/fuel rows. All selected raw outputs matched frozen
endpoint oracles, with precisely the already authorized Stage 1 scope
expansion: original `scope-nested-type` was refused by A (record-fields)
and admitted by B (scalar 1, fuel 4094, exact all four modes). Original
schema35 remains the semantic fixture. The same-work economic schema34
cohort removes that one row only, not any other refusal; six refusals
remain. Stage 3's previously qualified historical 35 chunks and distinct
TR positives are unchanged separate evidence, not rerun here.

| Cohort | Cases | Admitted | Instructions | Whole fuel |
|---|---:|---:|---:|---:|
| WC10 | 10 | 10 | 2430 | 23297 |
| Count32 | 32 | 32 | 896 | 130176 |
| Common schema34 | 34 | 28 | 1007 | 138802 |

All 24 actual economic processes ran serial ABBA; compile-only and whole
aggregates exact all arms, compile fuel zero. Same pinned official Linux
x86_64 musl Crabc XSH 4201fdd5 runtime, same unchanged measure driver,
cache off, force-frames cleared during measurements. No profiling
injection or new native implementation. Whole adds certificate execution;
compile-only includes compiler plus driver loop, not host runtime
preparation alone.

## Direct observed metrics

Conservative signed reduction = 100 × (1 − max(B1,B2)/min(A1,A2)).
Positive means reduction; negative means increase. The execution
allocation counters are cumulative requests/bytes, not retained heap.
All six allocation A/A count and byte repeatability gates pass ≤2%;
maximum A/A spread is below 0.002%. Raw B/B, end live bytes and all
other stats are retained. Peak tracked execution bytes and wait4 process
maximum RSS are distinct observations.

| Cohort | Work | Alloc bytes | Alloc requests | Peak tracked bytes | Max RSS |
|---|---|---:|---:|---:|---:|
| WC10 | compile | +88.11% | +85.13% | -21.57% | -13.60% |
| WC10 | whole | +82.54% | +70.53% | -20.40% | -13.06% |
| Count32 | compile | +90.96% | +88.56% | -29.88% | -12.69% |
| Count32 | whole | +88.53% | +82.34% | -26.91% | -12.87% |
| Common schema34 | compile | +90.84% | +88.79% | -24.70% | -12.52% |
| Common schema34 | whole | +88.79% | +83.76% | -22.79% | -12.40% |

The actual process CPU (wait4 user+system) and parent wall observations
are separate from the instrumented runtime counters. Timing uses the
preregistered ≤5% host aggregate steal per process, ≤5% A/A and B/B
for both total and run-inclusive CPU, and independently ≤10% for both
total and run-inclusive wall. Report held observations without treating
them as qualified speedups. Max observed aggregate steal <1%.

| Cohort | Work | Process CPU reduction | CPU gate | Parent wall reduction | Wall gate |
|---|---|---:|---|---:|---|
| WC10 | compile | 63.57% | pass | 63.81% | pass |
| WC10 | whole | 52.45% | pass | 52.65% | pass |
| Count32 | compile | 61.87% | pass | 61.56% | pass |
| Count32 | whole | 52.86% | held | 52.28% | held |
| Common schema34 | compile | 63.42% | pass | 63.79% | pass |
| Common schema34 | whole | 60.54% | held | 60.67% | pass |

Count32 whole B/B process CPU 13.666%, run-inclusive CPU 13.816%,
process wall 15.860%, run-inclusive wall 15.944%: both timing gates
held. Common schema34 whole B/B process CPU 4.588%, but run-inclusive
CPU 5.121%: CPU held, wall passes. All compile timing gates and WC10
whole timing gates pass. No noise retry or cherry-picking. Each
measurement is scoped to this exact instrumented cloud environment;
there is no overall qualified CPU claim, quiet-host timing guarantee,
native/production speed or memory improvement claim.

The allocation reduction is substantial but not free: peak tracked bytes
increase 20.40–29.88% and observed max RSS increases 12.40–13.60% across
these cohorts. Full raw metrics and scope are retained, not collapsed into
a single score. No isolated certificate timing is inferred by subtracting
unpaired compile and whole extrema, no per-stage ratios are compounded,
and no extrapolation to other consumers, platforms, or production.
