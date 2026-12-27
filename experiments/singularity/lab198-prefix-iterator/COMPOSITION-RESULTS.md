# Current-compiler composition: PASS

This is separate semantic qualification, not an additional economic trial.
The original isolated result and prereg remain unchanged.

The final LAB194 preview a16506a3f61a65a42a077780dcad8508f498fc4c was
verified against landed master f840fb3a365832fa7fa7ee90a02b44f02199291b
(#206), with all 21 relevant source, harness, fixture and archive Git
blob IDs exactly equal. The tested candidate differs from the seven common
modules only in numeric.xsh, Git blob 0ee40dd5bc3c4d67865d0a845375323c43d79311,
SHA256 03727217178faf0526527efb6ae017fa27571dc55241a96a1f8ef1058a65c26c.
See [plan](COMPOSITION-PLAN.md) and [reproduction](REPRODUCE-COMPOSITION.md).

The frozen controller exited 0 on the pinned official XSH 4201fdd5
Linux x86-64 runtime/checker. All 79 actual process observations have
raw stdout/stderr preserved, with all 14 checker calls clean (normal
checker timing only):

| Gate | Result |
|---|---|
| Direct prefix and lexical | Six complete raw observations, 4,784 direct cases plus 60 original lexical and 13 independent cases per outer route, byte-identical to isolated accepted archive |
| Old historical chunks | 35/35 exact; 1,567 sources, 1,301 success, 189 runtime, 2 budget, 64 refusals, 11 holds, 4,476 mode comparisons, zero errors; exact explicit 4096/default parity of 1,492 executed source observations (5,968 mode checks) |
| Typed donor, feature, refusal and independent residual controls | 20/20 exact; 129 source rows × 2 budgets × 2 outer routes = 516 full observations |
| Type and fuel controls | 4/4 exact raw observations (two scripts × two outer routes) |

All accepted original LAB194 combined raw stdout is unchanged: 38
full-family source/control cases qualify at explicit 16,384, while
default 4096 retains the six cap outcomes. Eleven no-schema historical
holds and the independent two-argument range hold remain; this is not full
XSH language or donor-library support. No new cancellation proof; the
isolated selected interruption is only the tested owned process.

The raw [composition archive](receipts-composition.tar.gz) contains 161
files (203,540 bytes before outer compression; 95,374-byte archive), SHA256
d48fda8301483710f1ff27cb043fedb8f71c4a321f88d0bd836b4480e810cc03.
It includes the 79 paired stdout/stderr observations, controller log and
two per-cohort JSONL indexes. [Input manifest](composition-inputs.sha256)
and [controller](compose.py) identify exact materialization; source/harness
identities are recorded in the plan.

The isolated whole requested-byte reduction was −12.85916% WC10,
−14.95023% Count32, −14.92448% Schema35, with tracked peak within bounds;
no combined allocation measurement was taken. These are allocation
request traffic and tracked peak observations, not process RSS, CPU, wall
latency, native performance or consumer qualification. This result supports
the single registered shared helper change, not an optimizer or production
XSH change.

## Independent final review

The independent checker fetched landed f840fb3a and verified 21/21 local
Git blob IDs, all 79 raw process records and stdout hashes/rc/stderr, all 35
historical bytes equal both #206 and isolated archives (including 5,968
explicit-4096 parity assertions), all 20 donor arms / 516 observations exact,
including 38 elevated and 32 default + six step-limit outcomes, 11
no-schema and one feature hold, and additional 29 + 4 + 10 receipts.
All four type/fuel observations (27 type refusals per outer route and
bounded fuel assertions) and six prefix/lexical observations exact.
Sole core source delta is the registered numeric body (+4/−1); two
added test-only helper harnesses are not core changes. Independent review:
scoped PASS; no combined economic claim.
