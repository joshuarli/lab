#!/bin/sh
# Runs in the xld lab container (unmodified pinned xld at /xld, harness at /perf).
# Collects interpreter/cache floor probes and full-link runtime-stats and profile reports.
set -eu
OUT=/perf/results
mkdir -p "$OUT"
sh /xld/dev/lab/tools.sh check
cat /proc/loadavg >"$OUT/batch-b-load.txt"
export XSH_PREPARED_CACHE=off
{
    date -u +%FT%TZ
    /opt/xsh/xsh /perf/floor.xsh -- startup /opt/xsh/xsh xsh --startup
    /opt/xsh/xsh /perf/floor.xsh -- empty /opt/xsh/xsh xsh /perf/empty.xsh
    /opt/xsh/xsh /perf/floor.xsh -- xld-version-cold /opt/xsh/xsh xsh /xld/src/main.xsh --version
    unset XSH_PREPARED_CACHE
    /opt/xsh/xsh /perf/floor.xsh -- xld-version-cache-fill /opt/xsh/xsh xsh /xld/src/main.xsh --version
    /opt/xsh/xsh /perf/floor.xsh -- xld-version-cache-hit /opt/xsh/xsh xsh /xld/src/main.xsh --version
    export XSH_PREPARED_CACHE=off
    date -u +%FT%TZ
} >"$OUT/batch-b-floor.tsv"
sh /perf/link_args.sh /xld/dev/runtime-fixture/inputs.tsv /xld/.work/tmp/runtime-fixture/objects /opt/sysroot/aarch64 aarch64 /tmp/xld-rs.out >/tmp/args.txt
set --
while IFS= read -r line; do set -- "$@" "$line"; done </tmp/args.txt
date -u +%FT%TZ >"$OUT/batch-b-rs-start.txt"
/opt/xsh/xsht runtime-stats --json "$OUT/runtime-stats-full-aarch64.json" /xld/src/main.xsh -- "$@" >"$OUT/rs-full.stdout" 2>"$OUT/rs-full.stderr" || echo "runtime-stats exit=$?" >>"$OUT/batch-b-exits.txt"
date -u +%FT%TZ >"$OUT/batch-b-rs-end.txt"
sha256sum /tmp/xld-rs.out >"$OUT/rs-full-output.sha256"
date -u +%FT%TZ >"$OUT/batch-b-profile-start.txt"
/opt/xsh/xsht profile --json "$OUT/profile-full-aarch64.json" --quiet /xld/src/main.xsh -- "$@" >"$OUT/profile-full.stdout" 2>"$OUT/profile-full.stderr" || echo "profile exit=$?" >>"$OUT/batch-b-exits.txt"
date -u +%FT%TZ >"$OUT/batch-b-profile-end.txt"
sha256sum /tmp/xld-rs.out >"$OUT/profile-full-output.sha256"
cat /proc/loadavg >"$OUT/batch-b-load-end.txt"
echo done
