#!/bin/sh
# oMLX 0.8.8 control arm on m1-max for the hot-cache window: warm TTFT (omlx_speed.py main)
# and the matched HTTP concurrency probe (hotcache-conc.py). usage: omlx.sh OUTDIR
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1 PYTHONNOUSERSITE=1
STATE="$HOME/.omlx"
BIN="$STATE/builds/5a4b22628d5b209bab020c29ee951bf2add16c44/bin/omlx"
W=/Users/josh/repos/lab/.work/wt/xinfer-levers
EV=$W/lab/evidence/refresh
OUTDIR=$1
mkdir -p "$OUTDIR" "$STATE/cache" "$STATE/logs"
OUTDIR=$(cd "$OUTDIR" && pwd)
cd "$STATE"
"$BIN" serve --base-path "$STATE" --model-dir "$STATE/models" --host 127.0.0.1 --port 8010 \
  --memory-guard-gb 64 --max-concurrent-requests 4 --hot-cache-max-size 4GB \
  --paged-ssd-cache-dir "$STATE/cache" --paged-ssd-cache-max-size 32GB \
  --headless --no-hf-cache > "$OUTDIR/omlx-hotcache-serve.log" 2>&1 &
server_pid=$!
trap 'kill $server_pid 2>/dev/null || true' EXIT
ready=0; i=0
while [ $i -lt 120 ]; do
  if curl -sS --max-time 2 http://127.0.0.1:8010/v1/models >/dev/null 2>&1; then ready=1; break; fi
  i=$((i+1)); sleep 1
done
if [ "$ready" -ne 1 ]; then echo NOT_READY; tail -5 "$OUTDIR/omlx-hotcache-serve.log"; exit 1; fi
echo "READY pid=$server_pid load=$(/usr/sbin/sysctl -n vm.loadavg)"
cd "$W"
/opt/homebrew/bin/python3 -B xinfer/native/omlx_speed.py http://127.0.0.1:8010 Muse-Glimmer-1.5-30B-oQ4e "$server_pid" 2k,16k 16 "$OUTDIR/omlx-warm-2k16k.json"
echo "omlx warm done load=$(/usr/sbin/sysctl -n vm.loadavg)"
/opt/homebrew/bin/python3 -B "$EV/2027-01-02-xinfer-hotcache-conc.py" http://127.0.0.1:8010 "$OUTDIR/omlx-conc-2k.json" | tee "$OUTDIR/omlx-conc.log"
echo "end omlx load=$(/usr/sbin/sysctl -n vm.loadavg)"
kill $server_pid 2>/dev/null || true
sleep 2
