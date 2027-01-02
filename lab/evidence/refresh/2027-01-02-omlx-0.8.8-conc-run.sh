#!/bin/sh
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/sbin:/usr/bin:/bin"
export TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1 PYTHONNOUSERSITE=1
STATE="$HOME/.omlx"
BIN="$STATE/builds/5a4b22628d5b209bab020c29ee951bf2add16c44/bin/omlx"
OUT=/Users/josh/repos/lab/.work/tmp/xinf7/omlx_conc.json
LOG=/Users/josh/repos/lab/.work/tmp/xinf7/omlx_serve.log
cd "$STATE"
"$BIN" serve --base-path "$STATE" --model-dir "$STATE/models" --host 127.0.0.1 --port 8010 \
  --memory-guard-gb 48 --max-concurrent-requests 4 --hot-cache-max-size 4GB \
  --paged-ssd-cache-dir "$STATE/cache" --paged-ssd-cache-max-size 32GB \
  --headless --no-hf-cache > "$LOG" 2>&1 &
server_pid=$!
trap 'kill $server_pid 2>/dev/null || true' EXIT
ready=0
i=0
while [ $i -lt 120 ]; do
  if curl -sS --max-time 2 http://127.0.0.1:8010/v1/models >/dev/null 2>&1; then ready=1; break; fi
  i=$((i + 1))
  sleep 1
done
if [ "$ready" -ne 1 ]; then echo NOT_READY; exit 1; fi
echo READY pid=$server_pid
cd /Users/josh/repos/lab/.work/wt/xinfer-7
/opt/homebrew/bin/python3 -B xinfer/native/omlx_speed.py conc http://127.0.0.1:8010 Muse-Glimmer-1.5-30B-oQ4e "$server_pid" 2k 8 "$OUT"
kill $server_pid 2>/dev/null || true
sleep 3
echo OMLX_CONC_DONE
