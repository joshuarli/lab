#!/bin/sh
# oMLX 0.8.8 cold prompt-eval probe on m1-max: starts oMLX with the three-way launcher flags,
# runs 2027-01-02-xinfer-omlx-prompt-probe.py (unique-prefix ~1.1K-token prompts, n=1 and n=4),
# kills the server. usage: omlx-prompt-probe.sh OUTDIR [TOKENS]
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1 PYTHONNOUSERSITE=1
STATE="$HOME/.omlx"
BIN="$STATE/builds/5a4b22628d5b209bab020c29ee951bf2add16c44/bin/omlx"
EV=$(cd "$(dirname "$0")" && pwd)
OUT=$1
TOKENS=${2:-1100}
mkdir -p "$OUT" "$STATE/cache" "$STATE/logs"
OUT=$(cd "$OUT" && pwd)
cd "$STATE"
echo "== omlx prompt probe start $(date -u +%FT%TZ) load=$(/usr/sbin/sysctl -n vm.loadavg)" >> "$OUT/queue.log"
"$BIN" serve --base-path "$STATE" --model-dir "$STATE/models" --host 127.0.0.1 --port 8010 \
  --memory-guard-gb 64 --max-concurrent-requests 4 --hot-cache-max-size 4GB \
  --paged-ssd-cache-dir "$STATE/cache" --paged-ssd-cache-max-size 32GB \
  --headless --no-hf-cache > "$OUT/omlx-serve.log" 2>&1 &
server_pid=$!
trap 'kill $server_pid 2>/dev/null || true' EXIT
ready=0; i=0
while [ $i -lt 120 ]; do
  if curl -sS --max-time 2 http://127.0.0.1:8010/v1/models >/dev/null 2>&1; then ready=1; break; fi
  i=$((i+1)); sleep 1
done
if [ "$ready" -ne 1 ]; then echo NOT_READY; tail -5 "$OUT/omlx-serve.log"; exit 1; fi
echo "READY pid=$server_pid load=$(/usr/sbin/sysctl -n vm.loadavg)" >> "$OUT/queue.log"
/opt/homebrew/bin/python3 -B "$EV/2027-01-02-xinfer-omlx-prompt-probe.py" http://127.0.0.1:8010 "$OUT/omlx-prompt.json" "$TOKENS" > "$OUT/probe.log" 2>&1
kill $server_pid 2>/dev/null || true
sleep 2
echo "== omlx prompt probe end $(date -u +%FT%TZ) load=$(/usr/sbin/sysctl -n vm.loadavg)" >> "$OUT/queue.log"
cat "$OUT/probe.log"
