# LAB175 results: owner count is a useful allocation discriminator

**Research proceed to targeted boundary instrumentation; no shipping change or speed claim.** Frozen prereg 19074289; corrected constructor source heads 1e7afedb and d3b5fffe, all exact. Actual pinned Linux static Crabc prerelease 35e375 (Darwin publication failed, not full release). The initial parse stop (reserved `run`) and second M1 doc stop are retained as raw receipts with no stats. First correction uniformly renamed the wrapper `run_value`, introduced one common output binding; second prepended literal `##! Owned scalar helper group.` plus blank line each module, and `## Increment once.` before each export (64 across M1/M8). Independent CI reverse-verified all source corrections, exact manifest factor/oracle preservation; final manifest SHA `2485d0e7a2abd850e9b1198d0383b18cc54c5e68d7b7f6487e48fb9eb9b382f0`.

## Exact execution gate

Final 40 fresh processes: 10 ordinary (all passed before measurement), 20 instrumented (each variant A/B, B reverse order), 10 separate logical frontend reports. All statuses zero, stderr empty, ordinary/instrumented stdout exact independent Python seed+N JSON oracle, source manifests before/after exact. N32 output18 bytes, N128 output22 bytes. Phase validator exact pinned original LAB34 blob1ec11cb9: tracking, positive real phase totals, five disjoint count/bytes bucket sum equals construction, zero worker traffic. Frontend report tracking, root path/source/zero diagnostics and all counter numeric guards pass. Minimum observed available memory 4,622,976 KiB (above 1,572,864 KiB threshold). Sequential nice+10, no new binaries, no actual host operations in workloads. Root-approved limited overlap with Tansu's **semantic-only** replay (not allocation/economic timing); no wall/CPU/throughput claim.

Raw archive has 202 files, exact original bytes and per-file digests in `evidence-manifest.json`; losslessly decode base64, gzip and JSON mapping including every original stdout/stderr/report/guard/validator. Original successful data SHA decoded `f7edadfc50b5726bee32ce2ba1f39677cbc7c43c0252232e979f45d5f0983dd9`. `summary.json` contains all phase count/byte A/B samples, min/max ranges, absolute/ratio bounds, frontend AST/IR/inference counts and source shape. All **100 phase pairs** (five phases × ten variants × two traffic metrics) and construction count/bytes are exact A/A (every metric identical within variant; not broad stochastic reproducibility). No need to average deterministic pairs.

## Real allocation traffic (requested bytes/count, not retained memory)

| Arm | Helpers + run | Static additions | Calls in run | Check allocation count | Check bytes | Total construction bytes |
|---|---:|---:|---:|---:|---:|---:|
| P32 | 2 | 32 | 1 | 1,631 | 308,998 | 2,632,885 |
| S32 | 33 | 32 | 32 | 5,964 | 1,124,745 | 3,989,044 |
| C32 | 33 | 32 | 32 | 5,951 | 1,144,841 | 4,004,052 |
| R32 | 2 | 1 | 32 | 1,763 | 322,574 | 2,704,028 |
| P128 | 2 | 128 | 1 | 2,406 | 755,950 | 3,520,754 |
| S128 | 129 | 128 | 128 | 19,861 | 4,175,665 | 9,174,279 |
| C128 | 129 | 128 | 128 | 19,710 | 4,410,289 | 9,388,871 |
| R128 | 2 | 1 | 128 | 2,933 | 872,702 | 3,877,497 |
| M1 | 33 | 32 | 32 | 6,507 | 1,316,481 | 4,243,737 |
| M8 | 33 | 32 | 32 | 8,504 | 1,690,737 | 4,724,327 |

All arms do exactly N dynamic increments per seed; column "helpers + run" equals actual separate frontend function-body entries/lowered funcs in this fixture. This does not equate the count to file-range AssignmentFactOwner cardinality.

- **Owner-count contrasts**: S/P check-byte ratio 3.640x at N32 and 5.524x at N128 (check counts 3.657x/8.255x); S/R ratio3.487x/4.785x (counts3.383x/6.772x), consistent in both levels and exact disjoint A/B. S and P match static/dynamic arithmetic but differ calls, local declarations, AST, owner count. S and R match dynamic arithmetic/call count/site count but not static body size or owner count. R/P, both two body owners, check bytes1.044x/1.154x; static arithmetic moved from body to repeated call, so not an isolated call effect. Together favor a per-declaration/body-owner/fact-setup discriminator, not proof of a particular clone or allocation.
- **Distribution control:** S/C have identical declaration/call skeletons, numbers of static/dynamic additions, source bytes (2,645/10,037), AST statements (165/645), expressions (247/919), type nodes (99/387), token count and measured logical inference counters. S/C check bytes .982/.947 (concentrated arm *higher*, rather than many small bodies inherently wasteful); check counts1.002/1.008. Small differences relative to S/P/R, preserve this counterevidence. Identity-body/lower behavior differs, not a true equality proof; distribution not dominant in this slice. S/C compact publication bytes1.076/1.083, lower bytes~.999/.997. 
- **Module partition:** M8/M1 same33 actual body entries, all32 static/dynamic updates/calls, output, checked typed signatures; check count1.307x/bytes1.284x, total construction bytes1.113x, parse bytes1.030x, compact publication bytes1.004x, lower bytes1.050x. More module/import identities, namespaces, visibility and doc text (required 8 vs1 module headers) are confounds; one size only, no module-specific site or asymptotic claim.
- Fourfold N growth yields check bytes P2.447x, R2.705x, S3.713x, C3.852x. Only two sizes; no complexity/asymptotic extrapolation.

## Logical counter discriminator

All ten cells: actual frontend **fresh_variables=0, generated_constraints=0, unifications=0, successful_generic_call_resolutions=0**, despite scheme instantiations varying. These are actual independent diagnostic frontend counts, not allocation-site attribution; no assumption all type operations absent. 

| Arm | Body entries | AST stmt/expr/type | Scheme instantiations | Generalization / instantiation type visits | Output type nodes | Evidence nodes |
|---|---:|---|---:|---|---:|---:|
| P32 | 2 | 41/123/6 | 11 | 4/4 | 574 | 91 |
| S32 | 33 | 165/247/99 | 42 | 66/66 | 977 | 339 |
| C32 | 33 | 165/247/99 | 42 | 66/66 | 977 | 339 |
| R32 | 2 | 41/123/6 | 42 | 4/4 | 543 | 153 |
| P128 | 2 | 137/411/6 | 11 | 4/4 | 862 | 283 |
| S128 | 129 | 645/919/387 | 138 | 258/258 | 2,513 | 1,299 |
| C128 | 129 | 645/919/387 | 138 | 258/258 | 2,513 | 1,299 |
| R128 | 2 | 137/411/6 | 138 | 4/4 | 735 | 537 |
| M1 | 33 | 198/279/99 | 42 | 66/66 | 1,105 | 308 |
| M8 | 33 | 205/279/99 | 42 | 66/66 | 1,105 | 315 |

All reported counters, including pattern/CST/root token/root source size and lower counts, in summary. Module root diagnostics can include reachable AST/body work, but token/CST/root bytes are not whole-module source count; source manifest has total bytes. No direct comparison of frontend report's allocation traffic to runtime stats.

## Source-grounded next step

Check phase wraps **whole checker**, including signature generalize/publish; compact-only declaration publication bucket is `Checker::compact_declarations`, not all declaration work (runner.rs634b8362:794–806,838–844). A body entry in stmt.rs3607c904:5115–5121/5165–5168 clones scopes and begins constraints, ends local constraints and restores (5389–5395). local_inference.rs6fa63a34:546–608 runs solve/close/drain/validation and publishes per-owner results; decl.rs c42099e6:1320–1371 finalizes signatures. Assignment facts' owner key is SourceId/statement range, not callable count. Module-record merge and full/compact-only module path remain separate (module_record.rs1c56f9c2:671–726, module_driver.rs e55eb9ac:336–354, check.rs edc5a75e:805–904).

**Priority hypothesis:** monomorphic callable owner setup/publication and width of visible scopes may be a significant coarse check allocator even in absence of generic solving, not generic-instantiation count alone. Next controlled owner count × visible-scope-width difference-in-differences, then larger-host instrumentation keyed to actual body-check entry, scopes `clone` row count, local constraints drain/close/fact inserts, pending generalization/signature publish, cached import owner rebases and module fact merge rows. Use disjoint nested counters (not overlapping totals), exact call/AST/source shape, invariant output and verifier + raw A/B, at least four sizes and actual XTS/XLD project profiles. Do not optimize scope cloning or merge based on aggregate ratio without direct witness. This is a controlled tiny deterministic pure fixture, not real whole-project contribution, performance proof, or production integration.
