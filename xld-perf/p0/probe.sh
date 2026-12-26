#!/bin/sh
# Runs in the xld-lab container: reduced row-read probe under the unpatched and
# patched XSH runtime builds (runtime-stats allocation totals).
set -eu
OUT=/perf/p0/results
export XSH_PREPARED_CACHE=off
cat /proc/loadavg >"$OUT/probe-load.txt"
for v in base p0; do
    xsht=/xshbin/xsht-be6-$v
    for mode in base row_len cell is_dead; do
        for cfg in "130 40" "130 4000"; do
            set -- $cfg
            "$xsht" runtime-stats --json "$OUT/row-$v-$mode-$1-$2.json" /perf/p0/repro/row_read_probe.xsh -- "$mode" "$1" "$2" >/dev/null 2>&1 || echo "row-$v-$mode exit=$?" >>"$OUT/exits.txt"
        done
    done
done
echo done
