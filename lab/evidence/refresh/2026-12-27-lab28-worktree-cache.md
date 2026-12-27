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

Pending.
