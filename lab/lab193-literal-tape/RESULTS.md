# LAB193 result — reject narrowly closed literal-tape summarization

Exact prereg d07e1b1a74da969e25cf796fcf7208d354fff2f2, frozen controller d2ceb38e0011c52c47585dc3c436b5d018494663 SHA256 80ba23ad6a1b0f3f0e640b0ca3f26b16a9d98a6415baea651595c9da4aec015b. First and only static inventory status0, empty stderr. Actual raw 18,028 bytes SHA256 47cf5f84ef7fdbc5d364bcad48c288ff8260ef52b3894c1c14e2aced24288a83. No XSH invocation or new evaluator/IR output, no compiler change, no Lean run. Python read-only decoding and static examination of exact previously emitted admitted Programs, arbitrary precision integers; verifies immutable current source/blob identities and all old/new input digests, source IDs and historical raw IR hashes, A1/A2 real LAB186 baseline bytes.

| Cohort | All function/PC occurrences | Entry-static reachable function/PC occurrences | Eligible windows/covered PCs | Distinct eligible window code+signature | Dedup eligible PCs / reachable dedup PCs |
|---|---:|---:|---:|---:|---:|
| #171 WC10 original XTS donor/data | 50 / 2430 | 50 / 2430 | 0 / 0 | 0 | 0 / 270 |
| #171 Count32 real XLD donor/data | 64 / 896 | 64 / 896 | 0 / 0 | 0 | 0 / 276 |
| #171 schema35 (28 admitted, 7 refused) | 118 / 1007 | 54 / 519 | 3 / 6 (1.156%) | 2 | 6 / 448 |
| Older LAB140 actual 150 (historical only) | 397 / 6609 | 296 / 4261 | 28 / 56 (1.314%) | 5 | 56 / 2058 |

All three current material gates fail predeclared ≥5% nonoverlapping eligible PCs plus diversity. Both real data cohorts have **zero** eligible windows. Current schema35 just three two-PC `int; neg` windows (two occurrences of -2 in corrected-first-error-full and one -1 in result-record-try-err), two source IDs, no faults inside any admitted window. Historical28 all the same unary shape and no fault windows, cannot rescue current negative. Qualifying source has many dynamic values/record field reads and constructor arguments, not closed literal computation. Literal arguments feeding records/lists/calls are outside this exact mechanism; never count them as potential scalar expression folding. Zero candidate windows in real donor runs is decisive within this scope, not proof all optimizations absent or that other program sources have no constants.

No Lean theorem run or implementation commission as preregistered. Observational fuel model and first-fault horizon remains a useful legality contract but this opportunity does not merit integration on present evidence. The arithmetic/source rules used by static screen are not an independent proof of actual runtime/cancellation behavior, source span mapping or compiler correctness. We have no real admitted checked-fault tape case here and do not construct new examples to rescue the gate. Next investigate truly dynamic expression/ownership/checking work on actual evidence, not relaxing scope or inventing large literal workloads.

Reproduce on exact immutable Lab e01e061c547a8cd46f9dca9ea6d8f51b7c16b5c7 and archived LAB186 A1/A2 baseline output (WC10 SHA792b691f51d2ae8f86dfd57e382ab6527b8a21ce37a6edec42b29165d218670c, Count32 SHA15c02d6fff0a4d95f23d506c50a002cb5b47526268d34e321071dc721bd70204), reconstruct paths `A{1,2}-{wc10,count32}-profile/stdout` from owner archive. `python inventory.py <exact Lab checkout> <receipt root> > inventory.raw.json`. No external network, no XSH binary, source test, model, or real workload execution by this experiment. The original LAB186 output paths were frozen owner read-only receipts; crosslink via exact hashes rather than duplicate large result bodies. Retain existing compiled Programs/fuel and all historical evidence.

## Independent recovery review (2026-12-27)

The original receipt above is preserved. Its WC10 and Count32 primary A1/A2
Program/Fuel stdout bodies are owner-reported, not independently reproduced:
the named owner-local archive was unavailable in the recovery cloud and no
corresponding durable LAB186 branch/archive was found during the review. The
reported zero windows for those two cohorts therefore remain unverified by
this recovery review. Do not describe all three gates as independently measured.

The negative disposition nevertheless does **not** depend on those missing
bodies. [Independent review](reviewer-receipt.md) uses the immutable existing
schema35 Program data and a separately written permissive type-only upper
bound: at most 9/519 reachable static PC occurrences (1.734%), including all
overlapping candidate windows and even one excluded control-flow window.
This fails the preregistered 5% threshold before adding stricter eligibility
conditions. The gate is a conjunction: one failed arm independently rejects
this hypothesis, so no new XSH invocation, proof, optimizer, timing or
performance claim is warranted.
