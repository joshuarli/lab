#!/bin/sh
# Paired P1 dense scalar-list measurement of the xld runtime-fixture link on
# aarch64. Runs inside xld-lab (no network). Mounts:
#   /xld (xld source + objects-aarch64), /xshbin (xsh-base, xsh-p1, xsht-base, xsht-p1),
#   /perf (lab xld-perf harness), /perf/results (outputs).
set -eu
OUT=/perf/results
mkdir -p "$OUT"
uname -m >"$OUT/host.txt"
grep -m1 -E "model name|Hardware" /proc/cpuinfo >"$OUT/cpu.txt" 2>/dev/null || true
cat /proc/loadavg >"$OUT/load-start.txt"
export XSH_PREPARED_CACHE=off
rm -rf /tmp/objects
cp -R /xld/.work/tmp/runtime-fixture/objects-aarch64 /tmp/objects
ls /tmp/objects | wc -l > "$OUT/objects.txt"

sh /perf/link_args.sh /xld/dev/runtime-fixture/inputs.tsv /tmp/objects /opt/sysroot/aarch64 aarch64 /tmp/out-mold.out > /tmp/mold-args.txt
set --
while IFS= read -r line; do set -- "$@" "$line"; done < /tmp/mold-args.txt
/opt/xsh/xsh /perf/floor.xsh -- mold /opt/donor/mold mold "$@" >"$OUT/mold.floor" 2>"$OUT/mold.stderr" || true
sha256sum /tmp/out-mold.out > "$OUT/mold.sha256"

run_plain() {
    v=$1; xsh=$2; round=$3
    sh /perf/link_args.sh /xld/dev/runtime-fixture/inputs.tsv /tmp/objects /opt/sysroot/aarch64 aarch64 "/tmp/out-$v.out" > "/tmp/args-$v.txt"
    set --
    while IFS= read -r line; do set -- "$@" "$line"; done < "/tmp/args-$v.txt"
    cat /proc/loadavg >"$OUT/load-plain-$v-$round.txt"
    /opt/xsh/xsh /perf/floor.xsh -- "plain-$v-$round" "$xsh" xsh /xld/src/main.xsh -- "$@" >"$OUT/plain-$v-$round.floor" 2>"$OUT/plain-$v-$round.stderr" || true
    sha256sum "/tmp/out-$v.out" > "$OUT/plain-$v-$round.sha256"
}

run_inst() {
    v=$1; xsh=$2; round=$3
    sh /perf/link_args.sh /xld/dev/runtime-fixture/inputs.tsv /tmp/objects /opt/sysroot/aarch64 aarch64 "/tmp/out-$v.out" > "/tmp/args-$v-inst.txt"
    set --
    while IFS= read -r line; do set -- "$@" "$line"; done < "/tmp/args-$v-inst.txt"
    cat /proc/loadavg >"$OUT/load-inst-$v-$round.txt"
    XLD_TIMING="/tmp/timing-$v-$round.tsv" /opt/xsh/xsh /perf/floor.xsh -- "inst-$v-$round" "$xsh" xsh /xld/src/main.xsh -- "$@" >"$OUT/inst-$v-$round.floor" 2>"$OUT/inst-$v-$round.stderr" || true
    cp "/tmp/timing-$v-$round.tsv" "$OUT/inst-$v-$round.timing" 2>/dev/null || true
    sha256sum "/tmp/out-$v.out" > "$OUT/inst-$v-$round.sha256"
}

run_rs() {
    v=$1; xsht=$2; round=$3
    sh /perf/link_args.sh /xld/dev/runtime-fixture/inputs.tsv /tmp/objects /opt/sysroot/aarch64 aarch64 "/tmp/out-$v.out" > "/tmp/args-$v-rs.txt"
    set --
    while IFS= read -r line; do set -- "$@" "$line"; done < "/tmp/args-$v-rs.txt"
    cat /proc/loadavg >"$OUT/load-rs-$v-$round.txt"
    "$xsht" runtime-stats --json "$OUT/rs-$v-$round.json" /xld/src/main.xsh -- "$@" >"$OUT/rs-$v-$round.stdout" 2>"$OUT/rs-$v-$round.stderr" || echo "rs-$v-$round exit=$?" >>"$OUT/exits.txt"
    sha256sum "/tmp/out-$v.out" > "$OUT/rs-$v-$round.sha256"
}

# Paired plain runs, alternating order per round.
run_plain base /xshbin/xsh-base 1
run_plain p1 /xshbin/xsh-p1 1
run_plain p1 /xshbin/xsh-p1 2
run_plain base /xshbin/xsh-base 2
run_plain base /xshbin/xsh-base 3
run_plain p1 /xshbin/xsh-p1 3

# Phase-marked runs (XLD_TIMING is env-gated in xld main), alternating order.
run_inst base /xshbin/xsh-base 1
run_inst p1 /xshbin/xsh-p1 1
run_inst p1 /xshbin/xsh-p1 2
run_inst base /xshbin/xsh-base 2

# Allocation totals from matched builds.
run_rs base /xshbin/xsht-base 1
run_rs p1 /xshbin/xsht-p1 1

/opt/xsh/xsh /xld/dev/runtime-fixture/compare.xsh -- /tmp/out-mold.out /tmp/out-p1.out aarch64 >"$OUT/compare-mold-p1.txt" 2>&1 || echo "compare mold p1 exit=$?" >>"$OUT/exits.txt"
/opt/xsh/xsh /xld/dev/runtime-fixture/compare.xsh -- /tmp/out-mold.out /tmp/out-base.out aarch64 >"$OUT/compare-mold-base.txt" 2>&1 || echo "compare mold base exit=$?" >>"$OUT/exits.txt"
for v in base p1; do
    "/tmp/out-$v.out" >"$OUT/run-$v.stdout" 2>"$OUT/run-$v.stderr" || echo "run-$v exit=$?" >>"$OUT/exits.txt"
done
cat /proc/loadavg >"$OUT/load-end.txt"
echo measure-done
