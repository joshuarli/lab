# TR69: separate newly admitted donor baseline (Stage 3)

Exact Lab Stage 3 merge [#217](https://github.com/joshuarli/lab/pull/217),
`1cca4cbac9b85f1cc41cf607bbba00cf19aa78cc`, official pinned XSH/xsht
4201fdd5 Linux binary pair. This is an **absolute baseline** for future
same-work measurements, distinct from the old WC10, Count32 and common34
longitudinal endpoint. The old original model refused the 69 TR sources.
There is no old admission-equivalent denominator and no old-vs-new speed
ratio. This is not the complete TR executable or native consumer.

## Exact workload and qualification

69 unchanged ordinary wrappers over the actual TR closure, 93,316 source
bytes, original ordered family fixture SHA256
`aaa7e13288a2ee687a87d5de058d13fe62bfbd5c7918422b9602f513aeb940d2`.
Prior actual pinned independent product reference: 138 observations
(checker and successful execution, both outer routes), all exact typed
expected answers, raw SHA256
`905fe3851644dda9dae6eb409a0b089ddb1cb26d4d21f3774cbb5a62740ab5a2`.
The existing Stage 3 semantic gate qualified all four modes, both outer
routes and explicit 4096/16384 logical fuel against these exact outputs;
raw complete Program/result/fuel receipts included. At default 4096
the 69 sources all admitted, summed instruction lengths 14,179, remaining
fuel 274,440 (min 2,928, max 4,079); at 16384 summed remaining 1,122,312,
every result identical and consumed fuel equal, no budget cases.

Existing unchanged measurement driver (SHA256
`e139ba6f6b083ca15497117ec4ec1ce8c32bcb9b64156ad3ae26e3be70a3e3c8`)
compiled each original source; whole arm additionally ran cert mode at
default budget. Only data envelope adapted to its existing record type:
exact id/source/oracle/order, actual prior reference status/stdout/error.
Current 15 source blobs independently matched landed Git identity.
Checker rc0, followed by four fresh processes prospectively sequenced
compile A1, whole A1, whole A2, compile A2. All exact registered aggregate
stdout, rc0, empty measured stderr: 69 admitted, 14,179 instructions,
compile fuel 0, whole fuel 274,440. Independent raw audit PASS.

## Absolute observations

All numbers below are actual instrumented shared-cloud process observations
at a single endpoint, two fresh A/A observations per workload (not percent
improvement). Allocation values refer to execution-phase cumulative
requests, tracked peak is separately observed. CPU is Linux wait4 process
user+system; wall includes spawn/join; OS max RSS is KiB.

| Metric | Compile A1 | Compile A2 | Whole A1 | Whole A2 |
|---|---:|---:|---:|---:|
| CPU (s) | 3.864861 | 3.922607 | 5.105027 | 5.118580 |
| Wall (s) | 3.877886 | 3.940701 | 5.127195 | 5.132014 |
| Allocation requests | 4,223,293 | 4,223,332 | 7,606,644 | 7,606,644 |
| Allocation bytes | 760,146,508 | 760,147,444 | 1,062,506,393 | 1,062,506,393 |
| Tracked peak bytes | 1,369,508 | 1,369,788 | 1,472,676 | 1,472,676 |
| OS max RSS (KiB) | 59,716 | 59,972 | 59,972 | 60,484 |
| Tracked live bytes at end | 0 | 0 | 0 | 0 |

| Instrumented phase (s) | Compile A1 | Compile A2 | Whole A1 | Whole A2 |
|---|---:|---:|---:|---:|
| run-inclusive CPU | 3.862256 | 3.916845 | 5.097181 | 5.113915 |
| preparation-inclusive CPU | .184192 | .158814 | .155710 | .163164 |
| execution-exclusive CPU | 3.678022 | 3.757849 | 4.941296 | 4.950683 |
| run-inclusive wall | 3.872055 | 3.930749 | 5.117735 | 5.122900 |
| preparation-inclusive wall | .184196 | .158909 | .155713 | .163168 |
| execution-exclusive wall | 3.687815 | 3.771655 | 4.961845 | 4.959663 |

CPU/wall repeatability gates pass both workloads (process CPU spread
1.494%/.265%, process wall 1.620%/.094%; run-inclusive also within limits).
Allocation repeatability passes (max count/byte spread .000924%).
Maximum observed host aggregate steal .6883%; all four under 5%.
Preparation-inclusive compile phase alone has ~16% A/A spread, and is
reported as an observation, not a qualified separate speed metric.
No quiet-host claim. Preparation is the outer XSH preparing the driver,
not the Lab compiler. Compile arm execution-exclusive contains Lab compile
and loop/accounting; whole arm also includes cert execution. Neither is
pure VM duration, and no subtraction is used to infer it. RSS includes
the instrumented outer process and is not product RSS. No native/product
adoption or speed claim.

Prior exact fixture/oracle, four semantic rows files, 15 source identities,
new checker and all four wait4/stats/raw observations are retained in the
receipt bundle. Original frozen input manifest SHA256
`298ce1e16733b64e18ba655aebc128a27bcb4e478e16a6018a512b81c6ea902a`,
raw receipt manifest
`27fafc75af6429cf64c2895b67b2da6385dfd0113759680df9ddde64d277be41`,
exact summary
`36c188fb8aafcb49636c96987b611ec8cc56367e2c886edee24787a4bc632277`.
Reproduction and path-only normalization details in [REPRODUCE.md](REPRODUCE.md).
