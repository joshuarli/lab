#!/bin/sh
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/sbin:/usr/bin:/bin"
export TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1 PYTHONNOUSERSITE=1
STATE="$HOME/.omlx"
BIN="$STATE/builds/5a4b22628d5b209bab020c29ee951bf2add16c44/bin/omlx"
mkdir -p "$STATE/cache" "$STATE/logs"
cd "$STATE"
exec "$BIN" serve --base-path "$STATE" --model-dir "$STATE/models" --host 127.0.0.1 --port 8010 \
  --memory-guard-gb 48 --max-concurrent-requests 4 --hot-cache-max-size 4GB \
  --paged-ssd-cache-dir "$STATE/cache" --paged-ssd-cache-max-size 32GB \
  --headless --no-hf-cache
