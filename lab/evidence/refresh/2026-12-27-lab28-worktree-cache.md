# LAB-28 worktree-cache isolation — prospective protocol

Registered before the first workload invocation. No candidate or production change.

## Exact bases

- XSH published `release-4201fdd5ccafb958839a81aa25558a671ed31d9c` x86_64 Crabc static product, xsh SHA256 `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`, xsht `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`; verify both.
- XTS `296bb3346211fa91a6b28aeca644ea636430ac5c`, exact source archive SHA256 `bdde57014a1eab1e9d38f08740df59dc3d599c02ac51bdebb758b02c27a09fe0`; rooted `xsh src/xts.xsh -- --help`, output exact same as no-cache reference, expected rc0, empty stderr. Imported mutation file `src/core/model.xsh`.
- XLD `a18d27b6dd885f487a7a7d65623753e9f6183bae`, exact source archive SHA256 `8855121130d7e90d33e2e5202b2b39554164a0f1883d3d65c819c10478ad906d`; rooted `xsh src/main.xsh -- --version`, same premise. Imported mutation file `src/cli/identity.xsh`.
- Prior exact published4201 real consumer controls passed; this is fixed-product research, not a new release qualification or proof of currently latest source. XSQLite intentionally excluded per its own correctness gate. No downloads or production source edits.

## Method

Extract each archive twice into distinct absolute A/B private directories; compare complete regular-file SHA256/path manifests and ensure no unexpected symlink; preserve original bytes. Set `XSH_MODULE_PATH=.`, private absolute temp/cache paths, prepared-cache oracle off (unset), force-frames disabled (unset), normal runtime, one process at a time. Share private 0700 cache across A and B, no existing user cache. First run cache off A/B exact outputs. One separate receipt-bearing sequence on each consumer and executable (xsh and xsht runtime-stats --json REPORT) with distinct cache directories: A1 miss/store, A2 first subsequent read, A3 trusted warm; B1 first other checkout, B2 subsequent, B3 warm; A4 return. Validate actual entry status and proof, record all entry rows and phase timings; do not infer cache hits from elapsed. Multiple entry rows should remain explicit. Preserve stdout/stderr/status exact compared with same binary/command off oracle; runtime-stats reporting separate from ordinary timing, no wall/CPU mixing. Cache file count and total regular bytes at each step.

Five fresh ordinary (no receipt/stats/tracing) rounds per consumer separate cache per round in exact same A1,A2,A3,B1,B2,B3,A4 order, `wait4` or equivalent per-process wall and CPU, plus peak RSS as supplemental. A3/A4 warm self-comparison noise; B3/A3 warm path/host control. Cold A/B medians vs within-checkout trusted-warm medians, difference absolute and ratios; baseline-first/order limitation. No statistical speed claim: >0.25s median cold-minus-warm and larger than observed maximum A3/A4 same-path absolute wall spread, and actual independent misses+warm hits, justify investigating a path-parametric verified representation. Otherwise defer/reject; even if material, admission and diagnostics design unknown. If noisy or wrong status, inconclusive.

After receipt sequence, in same A checkout use the designated imported source and cache: (1) change only mtime (bytes unchanged), (2) atomically replace regular file with identical bytes/mode, (3) append invalid UTF-8 byte to copied imported source while restoring prior mtime; run cached and cache-off negative oracle, must both fail with exact stdout/stderr/status and same path identity; (4) restore original bytes/mode, run cache and check clean reference exactly. Compare before/after source manifests. No bypass, metadata shortcut, symlink retarget or writes outside isolated A. If independent negative control differs, hold and report.

Optional separate `strace -c` actual A-warm and B-warm calls on receipt-qualified caches only if permitted; not ordinary timings or attribution of individual syscall costs, no retry/workaround if ptrace denied. Can omit if budget. Retain exact command, receipts, source/control SHA, total cache sizes and measured times; append all outcomes including failures and deviations. Preregistered before actual calls; collect raw evidence as portable JSON (omit machine-private paths). Bounded 10 minutes per combined campaign, 60 sec per invocation; stop on unexpected semantic failure or resource/permission issue. Serialize quiet slot with other researcher; no core, no external calls, no spend.

## Results

Completed exactly one bounded controller invocation, exit 0, 116/116 expected outcomes: 112 status0, four expected status2 invalid-source runs, **zero discrepancies**. 70 ordinary timing rows, 18 xsh receipt sequence/off rows, 10 xsh mutation/restore rows, 18 separately instrumented xsht rows. All source manifests equal across A/B and before/after mutations, no symlinks; XTS572 regular files (relative path/hash/mode manifest SHA256 `bc629b0ab587dca90ead0ba4dc7db1c442a55866294633301c4e80e25dba28fd`), XLD325 (`fa759b2284804b7736d9f0ce1a2a83bf24eeadae53f677e4324f5722b9944734`). Cache directories private. Executables and archive identities verified before running. Test controller [run.py](assets/lab28-worktree-cache/run.py) SHA256 `2044a7b6f0083114d7c32874e1ad47e595a640a0a23f07e38ae72dab2ef9478a`, exact raw aggregate original (private paths only in raw diagnostics, not JSON) SHA256 `66e51c0a8714b0622de0af512fe48395cce02dd9006546be184dcbed0afdcb57`; normalized portable JSON [XTS 58 rows](assets/lab28-worktree-cache/xts-results.json) and [XLD58](assets/lab28-worktree-cache/xld-results.json), with all observed receipts/timing/counters; each row includes exact stdout/stderr SHA and rc. Run from clean scratch with:

```sh
python3 run.py "$new_disposable_directory" "$verified_release_bin_dir" "$verified_archive_dir"
```

Archive dir contains the pinned tar.gz archives named xts.tgz/xld.tgz. This creates a new directory, not an existing checkout. Absolute diagnostic paths are naturally host-specific; within the same A tree exact byte equality to disabled oracle was asserted before normalizing the path for the portable digest below.

### Ordinary uninstrumented observations

Independent `wait4` direct child CPU and wall, five fresh caches per consumer in fixed A1,A2,A3,B1,B2,B3,A4 order. Receipt state established in the separate instrumented sequence, not inferred for each timing row. Same product/binary/args/files; no candidate. Wall ms and CPU ms median per step; RSS KiB is separate process peak, not tracked live allocation.

| Consumer | Step | Wall median (range) ms | CPU median ms | RSS median KiB |
|---|---|---:|---:|---:|
| XTS | A1 first | 5905.41 (5599.55–6128.36) | 5893.07 | 567984 |
| XTS | A2 subsequent | 602.24 (501.08–946.73) | 593.80 | 157128 |
| XTS | A3 warm | 104.96 (91.61–142.46) | 98.09 | 58504 |
| XTS | B1 first | 7055.95 (5666.54–7201.37) | 7026.69 | 568404 |
| XTS | B2 subsequent | 621.43 (489.79–771.41) | 618.04 | 157192 |
| XTS | B3 warm | 127.97 (96.29–134.47) | 122.06 | 58504 |
| XTS | A4 return | 105.55 (86.12–174.55) | 101.31 | 58504 |
| XLD | A1 first | 3492.49 (2635.73–4923.24) | 3502.97 | 377720 |
| XLD | A2 subsequent | 443.72 (416.93–628.84) | 439.83 | 124424 |
| XLD | A3 warm | 149.58 (126.71–199.80) | 147.05 | 55924 |
| XLD | B1 first | 3649.60 (2509.71–5031.46) | 3651.12 | 380500 |
| XLD | B2 subsequent | 512.86 (397.26–1496.41) | 507.59 | 124232 |
| XLD | B3 warm | 139.92 (130.62–210.18) | 137.13 | 55924 |
| XLD | A4 return | 136.99 (122.89–215.45) | 135.41 | 55924 |

XTS median within-round B1 minus B3 = **6923.57ms**, maximum A3/A4 same-path absolute wall difference 41.36ms. XLD difference **3509.68ms**, max A/A 76.91ms. Both exceed prospective 250ms and same-path spread by a wide margin. Sequential fixed ordering, host load variation and five trials mean these are bounded startup observations, not a statistical speed claim or p90. Wall/CPU from uninstrumented commands only. Optional strace omitted.

### Separate actual receipt state and storage

Both consumers: off A/B disabled; A1 `miss/stored/none`, A2 `hit/none/promoted`, A3 `hit/none/trusted`; B1 `miss/stored/none`, B2 promoted, B3 trusted; A4 trusted. XTS A1/B1 wall 8690.46/9060.68ms, A3/B3 105.28/104.81ms; XLD first 4047.32/3412.22ms, warm145.63/233.93ms. These receipt timings are distinct from ordinary timings.

XTS actual regular cache bytes 17,583,865 (4 files after A3) vs 35,167,666 (7 files after B3), XLD 11,194,023 vs22,387,982. Both independent second fills add almost exactly another complete image/proof footprint under the same private cache directory. No externally shared/untrusted content tested.

XTS trusted A3 receipt decode40.41ms, structure6.61ms, proof13.05ms, full verifier count0; A2 provisional full1065.54ms. XLD trusted A3 32.70/5.38/7.03ms likewise full0; A2 full287.56ms. Receipt namespaces not guaranteed exclusive beyond their actual implementation; do not sum as an exclusive full preparation attribution.

Metadata-only mtime touch and new inode with identical bytes preserve hit/trusted for both; invalid UTF-8 appended to actual imported file then restoring its prior mtime gives miss/store_declined, rc2, exact disabled oracle. Restore exact original bytes/mode gives hit/trusted, initial file manifest restored. Invalid diagnostics named the A tree, not B or old source; exact control included line/source location. Portable SHA256 with only experiment-root string replaced by literal `<experiment>`: XTS `8b3352c9613b4ff292543e31cdd7d676e5a925961347bfacc71e556cfc7f2f27` (src/core/model.xsh:586:1); XLD `f820eea469dcafe781676d5d9599433ec46f1e4e7c5a05a0fad32bf9909e387d` (src/cli/identity.xsh). Ordinary stdout off-oracle SHA256 XTS `c5758493876318ebd1183cf5d003fd760bca570350600fe31d632115347b9771`, XLD `3b24deddb4718cc50530c17a5361f5bba1209b8145dac87675aa98798a74368b`; stderr empty, exact matches all ordinary steps.

### Instrumented arm limitation / cold construction diagnosis

The frozen xsht invocations all completed with identical program stdout/status/stderr, but **no receipt and zero cache files**, even when cache requested. Source independently explains this: exact4201 `src/runner.rs:688-689` enables entries only when `phase_times.is_none()`; `src/runtime_stats.rs:252-268` runs the measured phase path. Thus all eighteen instrumented observations are cold preparation; cannot label A2/A3/B2/B3 as warm or compare their timings as cache hits. No substitute flags/tool/build. This also explains why warm attribution must use ordinary xsh receipt and not current xsht runtime-stats.

Actual first cache-off A instrumented result (single representative per consumer, full raw rows archived):

| Consumer | Prep wall ms | Parse/load | Check/solve/facts | Declaration publish | Lower/verify/install | Execution finish | Tracked construction peak B | Allocation traffic B | Allocation requests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XTS | 7537.07 | 137.05 | 5853.33 | 114.65 | 1430.68 | 14.57 | 490001379 | 3779060837 | 18444745 |
| XLD | 4327.41 | 147.96 | 1967.00 | 89.24 | 2122.19 | 198.33 | 388919778 | 1750481314 | 6061592 |

Tracked peaks and cumulative traffic differ from process RSS and cold file I/O; no allocation savings were attempted. Initial receipt/slow stats had another independent research profile active briefly; all ordinary trials were deliberately held until that lane finished. No timing overlap was knowingly scheduled during ordinary trials.

### Decision: REFINE

Observed repeated cold work in byte-identical isolated worktrees is material for agent iteration, separately from warm startup optimization or native generated files. The current safety behavior is correct and the same-path metadata-change arm is already handled; do not optimize metadata-only churn or drop validation. The exact image encoder includes `SourceDigests` names (absolute-workspace source label), not merely content (`src/loader.rs:1831-1838`, `src/runtime/eval/indexed/full/program_image.rs:2384-2389,2512-2523`). Current module identities and manifest layout also bind resolved names and canonical file keys. Relaxing the locator or copying a proof/image across paths is not a valid optimization.

Recommend a future separately preregistered experiment in the receiving XSH owner lane: content-addressed **context-independent checked/lowered units** with explicit source-slot mapping; use real existing unit-image extent/closure and prove resolution equivalence before materializing checkout-specific path/source/diagnostic state. Exact executable/toolchain/schema, source bytes, negative import probes, root ordering, symlink/current file identity, module context, declaration identity, selected CLI projection and full proof binding still required. Any ambiguity, different real dependency, missing/extra source, target/root ordering or tamper must fail closed and full-prepare. No reused current proofs without verifier/translation legality. Candidate must verify both A/B cold-vs-independent trusted paths (including full independent verifier, diagnostic path, runtime process.script_path, imported resource/error location, import shadow/alias, wrong roots, tampered normalized artifact, changed bytes+restored-mtime) plus ordinary required product gates. Suggested subsequent prospective target is at least half the B1 cold-minus-trusted time on both real consumers and no material fixed-path warm regression; independent source path semantics supersede performance. Current study provides baseline only, no implementation or production integration authority. 
