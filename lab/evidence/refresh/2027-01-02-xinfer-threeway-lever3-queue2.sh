#!/bin/sh
# Follow-up m1-max queue part 2: oMLX speed arm (fixed absolute outdir) and the pipelined
# decode-through-harness probes (2K and 16K). One GPU arm at a time.
# usage: queue2.sh OUTDIR
set -u
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
W=/Users/josh/repos/lab/.work/wt/xinfer-levers
K=$W/.work/tmp/xinfer-native
X6=/Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/x6
EV=$W/lab/evidence/refresh
OUT=$1
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
cd "$W"
load() { /usr/sbin/sysctl -n vm.loadavg; }
step() {
  name=$1; shift
  echo "== $name start $(date -u +%T) load $(load)" >> "$OUT/queue2.log"
  "$@" >> "$OUT/$name.log" 2>&1
  echo "== $name rc=$? end $(date -u +%T) load $(load)" >> "$OUT/queue2.log"
}
step omlx-speed sh "$EV/2027-01-02-xinfer-threeway-lever3-omlx.sh" speed "$OUT"

run_dh() {
  label=$1; repeats=$2; decode=$3; chunk=$4
  R=$(mktemp -d "$W/.work/tmp/measure/dh.XXXXXX")
  for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh http_transport.xsh prefix_cache.xsh; do cp "$W/xinfer/$f" "$R/"; done
  cp "$W/xinfer/policy/"*.xsh "$R/"
  cp "$X6/hf/config.json" "$X6/hf/tokenizer.json" "$R/"
  cp "$EV/2027-01-02-xinfer-threeway-lever3-decode-harness.xsh" "$R/dh.xsh"
  cd "$R"
  env DYLD_LIBRARY_PATH=$K/mlx/lib XSH_PREPARED_CACHE=off $K/xsh/target/release/xsht check dh.xsh >> "$OUT/dh-$label.log" 2>&1
  env DYLD_LIBRARY_PATH=$K/mlx/lib XSH_PREPARED_CACHE=off $K/xsh/target/release/xsh dh.xsh gpu "$X6/model" "$R" "$repeats" "$decode" "$chunk" >> "$OUT/dh-$label.log" 2>&1
  cd "$W"
  rm -rf "$R"
}
step dh-2k run_dh 2k 140 32 64
step dh-16k run_dh 16k 1080 32 64
echo "QUEUE2_DONE $(date -u +%T)" >> "$OUT/queue2.log"
