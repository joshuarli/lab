#!/bin/sh
# Runs in the xld lab container: reduced XSH kernels (runtime-stats + floor) and
# the equivalent Rust reference kernels on the same synthetic data.
# Requires /data and /rustbin/reference mounted.
set -eu
OUT=/perf/results
mkdir -p "$OUT"
cat /proc/loadavg >"$OUT/batch-g-load.txt"
export XSH_PREPARED_CACHE=off
for mode in symbols relocs; do
    /opt/xsh/xsht runtime-stats --json "$OUT/kernel-xsh-$mode.json" /perf/repro/parse_kernel.xsh -- /data "$mode" >"$OUT/kernel-xsh-$mode.stdout" 2>"$OUT/kernel-xsh-$mode.stderr" || echo "xsh parse $mode exit=$?" >>"$OUT/batch-g-exits.txt"
    /opt/xsh/xsh /perf/floor.xsh -- "xsh-parse-$mode" /opt/xsh/xsh xsh /perf/repro/parse_kernel.xsh -- /data "$mode" >>"$OUT/kernel-floor.tsv" 2>&1 || true
done
for mode in load emit; do
    /opt/xsh/xsht runtime-stats --json "$OUT/kernel-xsh-emit-$mode.json" /perf/repro/emit_kernel.xsh -- /data "$mode" >"$OUT/kernel-xsh-emit-$mode.stdout" 2>"$OUT/kernel-xsh-emit-$mode.stderr" || echo "xsh emit $mode exit=$?" >>"$OUT/batch-g-exits.txt"
    /opt/xsh/xsh /perf/floor.xsh -- "xsh-emit-$mode" /opt/xsh/xsh xsh /perf/repro/emit_kernel.xsh -- /data "$mode" >>"$OUT/kernel-floor.tsv" 2>&1 || true
done
for mode in copy_borrowed copy_cloning parse_symbols_owned parse_symbols_borrowed parse_relocs emit_load emit_naive emit_positioned; do
    /rustbin/reference "$mode" /data >"$OUT/kernel-rust-$mode.tsv" 2>"$OUT/kernel-rust-$mode.stderr" || echo "rust $mode exit=$?" >>"$OUT/batch-g-exits.txt"
    /opt/xsh/xsh /perf/floor.xsh -- "rust-$mode" /rustbin/reference reference "$mode" /data >>"$OUT/kernel-floor.tsv" 2>&1 || true
done
# Re-run timing floors for each kernel without runtime-stats instrumentation.
for mode in symbols relocs; do
    /opt/xsh/xsh /perf/floor.xsh -- "xsh-parse-$mode" /opt/xsh/xsh xsh /perf/repro/parse_kernel.xsh -- /data "$mode" >>"$OUT/kernel-floor.tsv" 2>&1 || true
done
for mode in load emit; do
    /opt/xsh/xsh /perf/floor.xsh -- "xsh-emit-$mode" /opt/xsh/xsh xsh /perf/repro/emit_kernel.xsh -- /data "$mode" >>"$OUT/kernel-floor.tsv" 2>&1 || true
done
cat /proc/loadavg >"$OUT/batch-g-load-end.txt"
echo done
