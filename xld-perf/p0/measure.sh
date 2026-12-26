#!/bin/sh
# Runs in the xld-lab container (aarch64): measures the xld runtime-fixture link
# with paired unpatched (base) and patched (p0) XSH builds from the same pinned
# source revision and toolchain, plus the pinned release pair.
# Mounts: /xld (pinned xld source + objects), /xld-inst (instrumented copy),
# /xshbin (xsh-be6-base, xsh-be6-p0, xsht-be6-base, xsht-be6-p0),
# /perf (lab harness, written under /perf/p0/results).
set -eu
OUT=/perf/p0/results
mkdir -p "$OUT"
uname -m >"$OUT/host.txt"
grep -m1 -E "model name|Hardware" /proc/cpuinfo >"$OUT/cpu.txt" 2>/dev/null || true
cat /proc/loadavg >"$OUT/load-start.txt"
export XSH_PREPARED_CACHE=off
rm -rf /tmp/objects
cp -R /xld/.work/tmp/runtime-fixture/objects /tmp/objects

# Mold reference output for comparison.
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
    /opt/xsh/xsh /perf/floor.xsh -- "inst-$v-$round" "$xsh" xsh /xld-inst/src/main.xsh -- "$@" >"$OUT/inst-$v-$round.floor" 2>"$OUT/inst-$v-$round.outer" || true
    cp /tmp/floor/floor.stderr "$OUT/inst-$v-$round.stderr"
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
run_plain base /xshbin/xsh-be6-base 1
run_plain p0 /xshbin/xsh-be6-p0 1
run_plain p0 /xshbin/xsh-be6-p0 2
run_plain base /xshbin/xsh-be6-base 2
run_plain base /xshbin/xsh-be6-base 3
run_plain p0 /xshbin/xsh-be6-p0 3
run_plain pinned /opt/xsh/xsh 1

# Instrumented xld phase marks, alternating order.
run_inst base /xshbin/xsh-be6-base 1
run_inst p0 /xshbin/xsh-be6-p0 1
run_inst p0 /xshbin/xsh-be6-p0 2
run_inst base /xshbin/xsh-be6-base 2

# Allocation totals from matched builds.
run_rs base /xshbin/xsht-be6-base 1
run_rs p0 /xshbin/xsht-be6-p0 1
run_rs pinned /opt/xsh/xsht 1

/opt/xsh/xsh /xld/dev/runtime-fixture/compare.xsh -- /tmp/out-mold.out /tmp/out-p0.out aarch64 >"$OUT/compare-mold-p0.txt" 2>&1 || echo "compare mold p0 exit=$?" >>"$OUT/exits.txt"
/opt/xsh/xsh /xld/dev/runtime-fixture/compare.xsh -- /tmp/out-mold.out /tmp/out-base.out aarch64 >"$OUT/compare-mold-base.txt" 2>&1 || echo "compare mold base exit=$?" >>"$OUT/exits.txt"
/opt/xsh/xsh /xld/dev/runtime-fixture/compare.xsh -- /tmp/out-mold.out /tmp/out-pinned.out aarch64 >"$OUT/compare-mold-pinned.txt" 2>&1 || echo "compare mold pinned exit=$?" >>"$OUT/exits.txt"
for v in pinned base p0; do
    "/tmp/out-$v.out" >"$OUT/run-$v.stdout" 2>"$OUT/run-$v.stderr" || echo "run-$v exit=$?" >>"$OUT/exits.txt"
done
cat /proc/loadavg >"$OUT/load-end.txt"
echo measure-done
