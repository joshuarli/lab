#!/bin/sh
# Runs in the xld lab container: copy/append probes, raw read floor, and instrumented
# phase marks on the aarch64 fixture from both the bind mount and a container-local copy.
set -eu
OUT=/perf/results
mkdir -p "$OUT"
cat /proc/loadavg >"$OUT/batch-d-load.txt"
getconf CLK_TCK >"$OUT/batch-d-clk.txt" 2>&1 || true
export XSH_PREPARED_CACHE=off
for mode in inline_blob_len inline_blob_byte inline_row_id call_blob_len call_blob_byte call_row_id call_sum_blob hoisted_field; do
    /opt/xsh/xsht runtime-stats --json "$OUT/copy-$mode.json" /perf/repro/copy_probe.xsh -- "$mode" >/dev/null 2>&1 || true
done
for n in 1000 2000 4000; do
    /opt/xsh/xsht runtime-stats --json "$OUT/parts-append-$n.json" /perf/repro/parts_probe.xsh -- "$n" append >/dev/null 2>&1 || true
    /opt/xsh/xsht runtime-stats --json "$OUT/parts-spread-$n.json" /perf/repro/parts_probe.xsh -- "$n" spread >/dev/null 2>&1 || true
done
{
    /opt/xsh/xsh /perf/floor.xsh -- raw-read-bind /opt/xsh/xsh xsh /perf/repro/read_inputs.xsh -- /xld/dev/runtime-fixture/inputs.tsv /xld/.work/tmp/runtime-fixture/objects
    rm -rf /tmp/objects-local
    cp -R /xld/.work/tmp/runtime-fixture/objects /tmp/objects-local
    /opt/xsh/xsh /perf/floor.xsh -- raw-read-local /opt/xsh/xsh xsh /perf/repro/read_inputs.xsh -- /xld/dev/runtime-fixture/inputs.tsv /tmp/objects-local
} >"$OUT/batch-d-read.tsv"
sha256sum /perf/repro/read_inputs.xsh >"$OUT/batch-d-read-script.sha256"
# Instrumented link on the bind mount and on the container-local object copy.
for where in bind local; do
    if [ "$where" = bind ]; then objects=/xld/.work/tmp/runtime-fixture/objects; else objects=/tmp/objects-local; fi
    sh /perf/link_args.sh /xld/dev/runtime-fixture/inputs.tsv "$objects" /opt/sysroot/aarch64 aarch64 "/tmp/xld-inst-$where.out" >"/tmp/args-$where.txt"
    set --
    while IFS= read -r line; do set -- "$@" "$line"; done <"/tmp/args-$where.txt"
    date -u +%FT%TZ >"$OUT/inst-$where-start.txt"
    /opt/xsh/xsh /perf/floor.xsh -- "xld-inst-$where" /opt/xsh/xsh xsh /xld/src/main.xsh -- "$@" >/dev/null 2>&1 || true
    cp /tmp/floor/floor.stderr "$OUT/phase-aarch64-$where.stderr"
    cp /tmp/floor/floor.stdout "$OUT/phase-aarch64-$where.floor"
    sha256sum "/tmp/xld-inst-$where.out" >"$OUT/phase-aarch64-$where.sha256"
    date -u +%FT%TZ >"$OUT/inst-$where-end.txt"
done
cat /proc/loadavg >"$OUT/batch-d-load-end.txt"
echo done
