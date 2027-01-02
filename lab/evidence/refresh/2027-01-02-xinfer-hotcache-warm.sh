#!/bin/sh
# Warm-TTFT HTTP arm on m1-max with the hot-cache xinfer build (serve_glimmer + prefix cache).
# usage: warm.sh BLOCK|default BLOCKS HOT_MB REPEATS TOKENS OUTDIR [PORT]
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
W=/Users/josh/repos/lab/.work/wt/xinfer-levers
K=$W/.work/tmp/xinfer-native
X6=/Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/x6
EV=$W/lab/evidence/refresh
BLOCK=$1; BLOCKS=$2; HOT_MB=$3; REPEATS=$4; TOKENS=$5; OUTDIR=$6; PORT=${7:-8077}
mkdir -p "$OUTDIR"
OUTDIR=$(cd "$OUTDIR" && pwd)
run=$(mktemp -d "$W/.work/tmp/measure/warm.XXXXXX")
trap 'kill ${gpid:-} 2>/dev/null || true; rm -rf "$run"' EXIT
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh http_transport.xsh prefix_cache.xsh; do cp "$W/xinfer/$f" "$run/"; done
cp "$W/xinfer/policy/admission.xsh" "$W/xinfer/policy/memory.xsh" "$W/xinfer/policy/blocks.xsh" "$run/"
cp "$W/xinfer/native/serve_glimmer.xsh" "$run/"
cp "$X6/hf/config.json" "$X6/hf/tokenizer.json" "$run/"
cd "$run"
export DYLD_LIBRARY_PATH=$K/mlx/lib XSH_PREPARED_CACHE=off
$K/xsh/target/release/xsht check serve_glimmer.xsh
peakfile="$OUTDIR/peak-b${BLOCK}-hot${HOT_MB}.kb"
if [ "$BLOCK" = default ]; then
  sh "$W/xinfer/native/rss_guard.sh" 24576 "$peakfile" \
    /usr/bin/env DYLD_LIBRARY_PATH="$K/mlx/lib" $K/xsh/target/release/xsh serve_glimmer.xsh gpu "$X6/model" "$PORT" 3 100000000 2048 8 > server.log 2>&1 &
else
  sh "$W/xinfer/native/rss_guard.sh" 24576 "$peakfile" \
    /usr/bin/env DYLD_LIBRARY_PATH="$K/mlx/lib" $K/xsh/target/release/xsh serve_glimmer.xsh gpu "$X6/model" "$PORT" 3 100000000 2048 8 "$BLOCK" "$BLOCKS" "$HOT_MB" > server.log 2>&1 &
fi
gpid=$!
i=0; ready=0
while [ $i -lt 120 ]; do
  if grep -q '^READY' server.log 2>/dev/null; then ready=1; break; fi
  i=$((i+1)); sleep 1
done
if [ "$ready" -ne 1 ]; then echo "not ready block=$BLOCK hot=$HOT_MB"; tail -5 server.log; exit 1; fi
echo "ready block=$BLOCK blocks=$BLOCKS hot_mb=$HOT_MB repeats=$REPEATS load=$(/usr/sbin/sysctl -n vm.loadavg)"
/opt/homebrew/bin/python3 -B "$EV/2027-01-02-xinfer-hotcache-warm.py" "http://127.0.0.1:$PORT" "$TOKENS" "$REPEATS" | tee "$OUTDIR/warm-b${BLOCK}-hot${HOT_MB}-r${REPEATS}.log"
ls cache-store/cache 2>/dev/null | wc -l > "$OUTDIR/blocks-b${BLOCK}-hot${HOT_MB}-r${REPEATS}.txt"
du -sh cache-store 2>/dev/null | cut -f1 > "$OUTDIR/store-b${BLOCK}-hot${HOT_MB}-r${REPEATS}.txt" || true
echo "end block=$BLOCK hot=$HOT_MB repeats=$REPEATS load=$(/usr/sbin/sysctl -n vm.loadavg)"
kill $gpid 2>/dev/null || true
sleep 2
