#!/bin/sh
# Runs in the xld-lab amd64 container on threadripper with the parameterized
# x86_64 fixture source mounted at /xld and the harness at /perf.
# Paired mold/xld fixture runs, interpreter floor, and raw read floor.
set -eu
OUT=/perf/results
mkdir -p "$OUT"
sh /xld/dev/lab/tools.sh check
uname -m >"$OUT/x86-host.txt"
cat /proc/loadavg >"$OUT/x86-load-start.txt"
grep -m1 "model name" /proc/cpuinfo >>"$OUT/x86-host.txt" 2>/dev/null || true
export XSH_PREPARED_CACHE=off
{
    date -u +%FT%TZ
    /opt/xsh/xsh /perf/floor.xsh -- startup /opt/xsh/xsh xsh --startup
    /opt/xsh/xsh /perf/floor.xsh -- empty /opt/xsh/xsh xsh /perf/empty.xsh
    /opt/xsh/xsh /perf/floor.xsh -- xld-version-cold /opt/xsh/xsh xsh /xld/src/main.xsh --version
    /opt/xsh/xsh /perf/floor.xsh -- raw-read-local /opt/xsh/xsh xsh /perf/repro/read_inputs.xsh -- /xld/dev/runtime-fixture/inputs.x86_64.tsv /xld/.work/tmp/runtime-fixture/objects-x86_64
    date -u +%FT%TZ
} >"$OUT/x86-floor.tsv"
for run in 1 2 3; do
    date -u +%FT%TZ >"$OUT/x86-fixture-$run-start.txt"
    cat /proc/loadavg >"$OUT/x86-fixture-$run-load.txt"
    /opt/xsh/xsh /xld/dev/runtime-fixture/run.xsh -- x86_64 >"$OUT/x86-fixture-$run.tsv" 2>"$OUT/x86-fixture-$run.stderr" || echo "fixture $run exit=$?" >>"$OUT/x86-fixture-exits.txt"
    date -u +%FT%TZ >"$OUT/x86-fixture-$run-end.txt"
done
cat /proc/loadavg >"$OUT/x86-load-end.txt"
echo done
