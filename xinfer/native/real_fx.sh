#!/bin/sh
set -eu
# Manual XINF-6 FX identity: pinned FX 0.0.20 client against the XSH native server.
device=${1:-gpu}
model=${XINFER_GLIMMER_MODEL:-"$PWD/.work/tmp/x6/model"}
meta=${XINFER_GLIMMER_METADATA:-"$PWD/.work/tmp/x6/hf"}
fx_bin=${FX_BIN:-"$HOME/.local/share/qwen4/fx/current/bin/fx"}
root=$PWD
work=$root/.work/tmp/xinfer-native
bin=$work/xsh/target/release
test -x "$bin/xsh" || { echo 'Run make xinfer-native-setup first' >&2; exit 1; }
test -x "$fx_bin" || { echo "missing pinned FX binary: $fx_bin" >&2; exit 1; }
test -d "$model" || { echo "missing checkpoint: $model" >&2; exit 1; }
python3 -B xinfer/native/glimmer_pin_verify.py "$model"
if lsof -nP -iTCP:8000 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "port 8000 is in use" >&2
  exit 1
fi
export TMPDIR="$root/.work/tmp"
run=$(mktemp -d "$TMPDIR/real-fx.XXXXXXXX")
fx_home=$(mktemp -d "$TMPDIR/real-fx-home.XXXXXXXX")
cleanup() {
  if [ -n "${server_pid:-}" ] && kill -0 "$server_pid" 2>/dev/null; then kill "$server_pid" 2>/dev/null || true; fi
  rm -r "$run" "$fx_home" 2>/dev/null || true
}
trap cleanup EXIT
interrupt_check() {
  trap - EXIT "$1"
  cleanup
  kill -s "$1" "$$"
}
trap 'interrupt_check HUP' HUP
trap 'interrupt_check INT' INT
trap 'interrupt_check TERM' TERM
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh prefix_cache.xsh http_transport.xsh; do
  cp "xinfer/$f" "$run/$f"
done
cp xinfer/policy/admission.xsh "$run/admission.xsh"
cp xinfer/policy/memory.xsh "$run/memory.xsh"
cp xinfer/policy/blocks.xsh "$run/blocks.xsh"
cp xinfer/native/serve_glimmer.xsh "$run/serve_glimmer.xsh"
cp "$meta/config.json" "$meta/tokenizer.json" "$run/"
cp -R fx/. "$fx_home/"
python3 - "$fx_home/settings.json" <<'PY'
import json, sys
path = sys.argv[1]
data = json.load(open(path))
model = data["providers"]["omlx"]["model_metadata"][data["models"]["omlx"]]
model["max_output_tokens"] = 24
model["context_window"] = 131072
json.dump(data, open(path, "w"), indent=2)
PY
cd "$run"
export DYLD_LIBRARY_PATH="$work/mlx/lib"
export XSH_PREPARED_CACHE=off
"$bin/xsht" check serve_glimmer.xsh
cap_mb=${XINFER_RSS_CAP_MB:-24576}
sh "$root/xinfer/native/rss_guard.sh" "$cap_mb" "$run/peak_rss_kb" \
  /usr/bin/env DYLD_LIBRARY_PATH="$work/mlx/lib" "$bin/xsh" serve_glimmer.xsh "$device" "$model" 8000 1 100000000 > server.log 2> server.err &
server_pid=$!
cd "$root"
i=0
while [ ! -s "$run/port.txt" ]; do
  i=$((i + 1))
  if [ "$i" -gt 600 ]; then echo "server did not become ready" >&2; cat "$run/server.err" >&2; exit 1; fi
  if ! kill -0 "$server_pid" 2>/dev/null; then echo "server exited early" >&2; cat "$run/server.err" >&2; exit 1; fi
  sleep 0.5
done
echo "server ready port $(cat "$run/port.txt")"
start=$(date +%s)
set +e
FX_BIN="$fx_bin" FX_HOME="$fx_home" FX_PROVIDER=omlx FX_MAX_CONCURRENT_SUBAGENTS=2 \
  timeout 1200 "$fx_bin" ask "Reply with the single word: ok" > "$run/fx.out" 2> "$run/fx.err"
fx_rc=$?
set -e
elapsed=$(( $(date +%s) - start ))
echo "fx rc=$fx_rc seconds=$elapsed"
kill "$server_pid" 2>/dev/null || true
wait "$server_pid" 2>/dev/null || true
peak_kb=$(cat "$run/peak_rss_kb" 2>/dev/null || echo 0)
echo "memory server_peak_rss_mb=$((peak_kb / 1024)) cap_mb=$cap_mb"
cp "$run/fx.out" "$root/.work/tmp/xinfer-real-fx.out"
cp "$run/fx.err" "$root/.work/tmp/xinfer-real-fx.err"
cp "$run/server.log" "$root/.work/tmp/xinfer-real-fx.server.log"
cp "$run/server.err" "$root/.work/tmp/xinfer-real-fx.server.err"
head -30 "$run/fx.out"
echo "--- fx stderr ---"
head -20 "$run/fx.err"
echo "--- server log ---"
head -10 "$run/server.log"
exit "$fx_rc"
