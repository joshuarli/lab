#!/bin/sh
# Serialized m1-max measurement queue for the lever-3 three-way table, 128K arm and reliability
# re-run. One GPU arm at a time; each step logs start/end UTC and 1-min load. Launched through
# the fleet's agent-admit (on macOS it runs the command directly; no cgroup tree exists).
# usage: queue.sh OUTDIR
set -u
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
W=/Users/josh/repos/lab/.work/wt/xinfer-levers
K=$W/.work/tmp/xinfer-native
X6=/Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/x6
EV=$W/lab/evidence/refresh
OUT=$1
mkdir -p "$OUT"
export XINFER_GLIMMER_MODEL=$X6/model XINFER_GLIMMER_METADATA=$X6/hf
export XINFER_ORACLE_PYTHON=$X6/venv-oracle/bin/python XINFER_OMLX_VENDOR=$X6/vendor_mlx_vlm
cd "$W"
load() { /usr/sbin/sysctl -n vm.loadavg; }
step() {
  name=$1; shift
  echo "== $name start $(date -u +%T) load $(load)" >> "$OUT/queue.log"
  "$@" >> "$OUT/$name.log" 2>&1
  echo "== $name rc=$? end $(date -u +%T) load $(load)" >> "$OUT/queue.log"
}

export SPEED_ONLY=2k,16k,32k
step bf16-speed sh xinfer/native/real_speed.sh bf16 "$OUT/bf16-speed-2k16k32k.json"
step omlx-speed sh "$EV/2027-01-02-xinfer-threeway-lever3-omlx.sh" speed "$OUT"
step warm-b64-2k sh "$EV/2027-01-02-xinfer-threeway-lever3-warm.sh" 64 512 140 8 "$OUT"
step warm-b64-16k sh "$EV/2027-01-02-xinfer-threeway-lever3-warm.sh" 64 512 1080 8 "$OUT"
step warm-b512-2k sh "$EV/2027-01-02-xinfer-threeway-lever3-warm.sh" 512 64 140 8 "$OUT"
step warm-b512-16k sh "$EV/2027-01-02-xinfer-threeway-lever3-warm.sh" 512 64 1080 8 "$OUT"
step xinfer-conc sh "$EV/2027-01-02-xinfer-threeway-lever3-conc.sh" "$OUT"
step omlx-conc sh "$EV/2027-01-02-xinfer-threeway-lever3-omlx.sh" conc "$OUT"
export SPEED_ONLY=128k
step xinfer-128k sh xinfer/native/real_speed.sh xinfer "$OUT/xinfer-speed-128k.jsonl"
unset SPEED_ONLY
step stage4-gpu sh xinfer/native/stage4.sh gpu
step stage5-gpu sh xinfer/native/stage5.sh gpu
step http-transport sh xinfer/native/http_transport_test.sh
step real-short sh xinfer/native/real_short.sh gpu
cp "$W/.work/tmp/xinfer-real-short.jsonl" "$OUT/real-short.jsonl" 2>/dev/null || true
echo "QUEUE_DONE $(date -u +%T)" >> "$OUT/queue.log"
