#!/bin/sh
# Runs in the xld lab container: per-call allocation scaling of aggregate field
# reads with the enclosing List length (copy_probe2 OBJECTS).
set -eu
OUT=/perf/results
export XSH_PREPARED_CACHE=off
cat /proc/loadavg >"$OUT/batch-h-load.txt"
for n in 130 650 1300; do
    for mode in is_dead address section layout_simple; do
        /opt/xsh/xsht runtime-stats --json "$OUT/scale-$mode-$n.json" /perf/repro/copy_probe2.xsh -- "$mode" "$n" >/dev/null 2>&1 || true
    done
done
echo done
