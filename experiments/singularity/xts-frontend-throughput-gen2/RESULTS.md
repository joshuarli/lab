# Gen-2 corrected donor: source and cache pass, performance inconclusive

This follow-up supersedes the status in the historical HANDOFF.md without changing the original 13 patches or single-run receipts. The corrected donor is a research artifact for the frozen XTS baseline, not an XTS main rebase, production promotion, or speedup claim.

## Exact correction

The original six rebased-252 patches reconstruct tree 734ec240381899814ddf3d724475494c5d868862 on XTS ca65e6cb88f213a00456235acb3d174c1d4e03c5. The seven original Gen-2 patches then reconstruct tree b44146f83deb2ef3fcdabc67be7748fdd17d3217. Patch 0008 is the exact correction diff, 69,417 bytes, SHA-256 fcf8a96f06999b9ea5266988f6426cc5b9cf9c82b574015dda0068e7a3de314b. It changes ten files (+436/-222) and produces local commit cd138aec967851bcfd0a94c217d4894b22403c86, tree 8027d4a107ef0b9a26d51ebdebc35269b087f7a4. Reconstruction identities and actual changed-file digests are in reconstruction.json.

- Rooted global declaration projection: the original donor reused incompatible root projections (historical negative: warm=201, cold=100, exit 3). The correction stores exact single-root snapshots and uses the ordered bounded traversal for multiple roots on shared decoded declarations; the frozen integrated positive fixture exits 0. Historical negative retained, not rerun or recast as a new result.
- Parser/scanner: preserve malformed union/intersection rollback behavior and use existing bytewise fallback above the tape's bounded capacity; do not silently truncate large member lists. Permanent differential, recovery, capacity and one-byte negative controls retained.
- Lint: the original 60-second gate timed out on the inherited donor. Prefix bisection located redundant empty-list type-annotation proof probes in variable_statement, and actual lint findings were corrected without weakening the rule or changing the values. Final exact source independently completed the unchanged lint gate twice with zero findings and one existing baseline note. The uncorrected rebased-252 tree remains the performance reference.
- The canonical Bun-equivalent driver records exact per-step exit, stdout/stderr and artifact provenance. Metrics and replay identity are tied to the actual pinned tool and source bytes.

## Source and cache correctness (Linux x86_64, locked XSH 72cf45b24)

| Gate | Actual result |
|---|---|
| Recursive conformance | 48/48 passed |
| Explicit xsht check src dev tests bench | 136 files, exit 0 |
| Existing native lint and 6000-member tests | Passed under original 60s and 120s limits |
| CommonJS check | Exit 0 |
| Scanner LUT one-byte mutation | Required exit 3 and expected line-separator divergence |
| Scanner restoration | Exit 0, original bytes restored; 6,859-token digest matches |
| Rooted projection positive | Exit 0, 46-byte expected stdout; empty stderr |
| Env-cache v8 | Independent earlier strict-runner cache-only run, 10 phases × 3 source arms, 30/30 verified |

Cache qualification covers disabled, miss, first-hit, trusted-warm, lib.dom change, dependency edge change, dependency content change, corrupt-cache recovery, unwritable-cache fallback and missing dependency. Exact raw file inventories, selected v8 keys, byte identity across arms, ordinary output/status, input mutation and failure-path checks were verified. This independent cache run was copied unchanged and reverified against the same source/tool/input pins by the collector verifier; the collector itself did not execute cache phases. A path-allowlisted projection and raw receipt hashes are in receipts/final-gen2-source-correctness.json.

## Performance: negative/inconclusive result

The original strict interleaved trial stopped on `A/A allocation mismatch scaling/parse_calls_transpile/50 main alloc_count`. Its failure receipt remains immutable. A separate five-pair same-context diagnostic on pristine main found all five exact-allocation pairs unequal (allocation counts 41,928–41,993, bytes 13,973,109–13,998,165); construction and controller counters matched, and semantic output/artifacts remained exact. This is observed allocation nondeterminism, not a changed gate.

A separate descriptive collector preserved the original A/A comparison and thresholds while continuing to capture rows classified as inconclusive. It completed 12 consumer + 15 scaling + 10 canonical Bun rows, 3 rotated blocks per row and 555 measured role samples. All 37 rows passed semantic parity and the actual reviewed offline verifier and sealed read-only re-verifier returned exit 2: semantic/integrity gates pass, performance inconclusive or regression.

| Original eligibility/control | Rows | Blocks |
|---|---:|---:|
| Allocation A/A exact | 6/37 | 19/111 |
| XTS A/A clock clean | 4/37 | 51/111 |
| Bun A/A clock clean | 0/10 | 3/30 Bun blocks |
| Combined original eligibility | 0/37 | 5/111 |
| Full original row gate | 0/37 | — |
| Small-project non-regression established | 0/11 applicable | — |

All comparative ratios are withheld; 106/111 blocks were inconclusive. Absolute observed ranges/medians are descriptive only, not qualified speedups or regressions. No thresholds changed, no small-project non-regression claim, no ARM64 or native distribution qualification, and no XTS adoption. Further work requires stable original A/A eligibility on appropriate independent capacity, not widening the acceptance gate.

## Evidence and verification scope

- `receipts/final-gen2-outcome.json`: path-free neutral audit index (source/tool/row/block digest and original control assessments, all comparative ratios null).
- `receipts/final-gen2-source-correctness.json`: explicitly projected source and cache evidence; raw hashes and status/byte identity are preserved, host paths/environment are omitted. Canonical per-phase content-inventory hashes are defined within the file.
- `receipts/final-gen2-verifier.log`: exact offline collector verifier stdout, including explicit inconclusive reasons and no success claim.
- `receipts/final-gen2-main-aa-diagnostic.json`: exact five-pair diagnostic aggregate.
- The full raw sealed local evidence remains retained separately; 16,671 receipt files, manifest 2,242,233 bytes, SHA-256 71a3309c07c3fedb70d7924ddcdfaaca12c82211e18634ddb3605ac1026bf033. Raw original summary SHA-256 3d0f56c3ed7aee14f919d0336d30c43bb20b8c4de3b6d7cd9be79096491f1cb0. Raw provenance and source/cache receipts are individually bound by hash within the neutral index. This public packet is not the raw evidence archive; it cannot independently rerun the archived read-only verifier without the original raw bytes. No raw host paths, credentials or full raw archive are included. The exact runnable source and reconstruction instructions support a new separately qualified replay without asserting reproduction of historical wall times.
