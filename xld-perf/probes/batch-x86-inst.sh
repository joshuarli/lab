#!/bin/sh
# Runs in the xld-lab amd64 container on threadripper with the instrumented
# x86_64 source mounted at /xld and the harness at /perf.
# Instrumented phase marks and xsht runtime-stats on the full x86_64 link.
set -eu
OUT=/perf/results
mkdir -p "$OUT"
sh /xld/dev/lab/tools.sh check
export XSH_PREPARED_CACHE=off
cat /proc/loadavg >"$OUT/x86-inst-load.txt"
sh /perf/link_args.sh /xld/dev/runtime-fixture/inputs.x86_64.tsv /xld/.work/tmp/runtime-fixture/objects-x86_64 /opt/sysroot/x86_64 x86_64 /tmp/xld-x86-inst.out >/tmp/args.txt
set --
while IFS= read -r line; do set -- "$@" "$line"; done </tmp/args.txt
/opt/xsh/xsh /perf/floor.xsh -- xld-inst-x86 /opt/xsh/xsh xsh /xld/src/main.xsh -- "$@" >"$OUT/x86-inst.floor" 2>&1 || true
cp /tmp/floor/floor.stderr "$OUT/phase-x86-inst.stderr"
cp /tmp/floor/floor.stdout "$OUT/phase-x86-inst.stdout"
sha256sum /tmp/xld-x86-inst.out >"$OUT/phase-x86-inst.sha256"
/opt/xsh/xsht runtime-stats --json "$OUT/runtime-stats-full-x86.json" /xld/src/main.xsh -- "$@" >"$OUT/rs-x86.stdout" 2>"$OUT/rs-x86.stderr" || echo "rs x86 exit=$?" >>"$OUT/x86-inst-exits.txt"
sha256sum /tmp/xld-x86-inst.out >"$OUT/rs-x86-output.sha256"
cat /proc/loadavg >"$OUT/x86-inst-load-end.txt"
echo done
