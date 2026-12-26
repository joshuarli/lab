#!/bin/sh
# Runs in the xld lab container: probes which call shapes copy List/Bytes fields.
set -eu
OUT=/perf/results
export XSH_PREPARED_CACHE=off
cat /proc/loadavg >"$OUT/batch-e-load.txt"
for mode in base layout_simple layout_result layout_loop layout_branch is_dead address section u32_bytes sum_gen inline_chain; do
    /opt/xsh/xsht runtime-stats --json "$OUT/copy2-$mode.json" /perf/repro/copy_probe2.xsh -- "$mode" >/dev/null 2>&1 || true
done
echo done
