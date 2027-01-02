#!/bin/sh
# xinfer HTTP concurrency arm on m1-max: serve_glimmer with the hot cache under rss_guard.
# usage: conc.sh HOT_MB OUTDIR [PORT] [BLOCK]
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
W=/Users/josh/repos/lab/.work/wt/xinfer-levers
K=$W/.work/tmp/xinfer-native
X6=/Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/x6
EV=$W/lab/evidence/refresh
HOT_MB=$1; OUTDIR=$2; PORT=${3:-8077}; BLOCK=${4:-512}
mkdir -p "$OUTDIR"
OUTDIR=$(cd "$OUTDIR" && pwd)
run=$(mktemp -d "$W/.work/tmp/measure/conc.XXXXXX")
trap 'kill ${gpid:-} 2>/dev/null || true; rm -rf "$run"' EXIT
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh http_transport.xsh prefix_cache.xsh; do cp "$W/xinfer/$f" "$run/"; done
cp "$W/xinfer/policy/admission.xsh" "$W/xinfer/policy/memory.xsh" "$W/xinfer/policy/blocks.xsh" "$run/"
cp "$W/xinfer/native/serve_glimmer.xsh" "$run/"
cp "$X6/hf/config.json" "$X6/hf/tokenizer.json" "$run/"
cd "$run"
export DYLD_LIBRARY_PATH=$K/mlx/lib XSH_PREPARED_CACHE=off
$K/xsh/target/release/xsht check serve_glimmer.xsh
peakfile="$OUTDIR/conc-peak-hot${HOT_MB}-b${BLOCK}.kb"
sh "$W/xinfer/native/rss_guard.sh" 24576 "$peakfile" \
  /usr/bin/env DYLD_LIBRARY_PATH="$K/mlx/lib" $K/xsh/target/release/xsh serve_glimmer.xsh gpu "$X6/model" "$PORT" 64 100000000 2048 8 "$BLOCK" 512 "$HOT_MB" > server.log 2>&1 &
gpid=$!
i=0; ready=0
while [ $i -lt 120 ]; do
  if grep -q '^READY' server.log 2>/dev/null; then ready=1; break; fi
  i=$((i+1)); sleep 1
done
if [ "$ready" -ne 1 ]; then echo "not ready hot=$HOT_MB"; tail -5 server.log; exit 1; fi
echo "ready conc hot_mb=$HOT_MB block=$BLOCK load=$(/usr/sbin/sysctl -n vm.loadavg)"
/opt/homebrew/bin/python3 -B "$EV/2027-01-02-xinfer-hotcache-conc.py" "http://127.0.0.1:$PORT" "$OUTDIR/xinfer-conc-hot${HOT_MB}-b${BLOCK}-2k.json" | tee "$OUTDIR/xinfer-conc-hot${HOT_MB}-b${BLOCK}.log"
echo "end conc hot_mb=$HOT_MB load=$(/usr/sbin/sysctl -n vm.loadavg)"
kill $gpid 2>/dev/null || true
sleep 2
