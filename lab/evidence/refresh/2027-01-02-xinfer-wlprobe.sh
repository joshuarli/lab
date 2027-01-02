#!/bin/sh
# m1-max only: instrumented 4-slot concurrent-workload probe (wall 150 s, N=4, hot 4096, block 512).
# Runs serve_glimmer with the workload time dashboard instrumentation (TICK/SUBMIT/ACCEPT/HUB lines)
# on a private copy of the xinfer sources, drives the LABS-17 harness for WALL seconds, then prints
# the tick histogram. No grader.
# usage: wlprobe.sh OUTDIR [WALL]
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
EV=$(cd "$(dirname "$0")" && pwd)
W=${XINFER_WORKTREE:-/Users/josh/repos/lab/.work/wt/xinfer-levers}
K=${XINFER_KIT:-$W/.work/tmp/xinfer-native}
X6=${XINFER_X6:-/Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/x6}
OUT=$1
WALL=${2:-150}
PORT=${XINFER_PROBE_PORT:-8079}
TASKS="$EV/2027-01-02-xinfer-workload-tasks.json"
rm -rf "$OUT"; mkdir -p "$OUT"
mkdir -p "$W/.work/tmp/measure"
run=$(mktemp -d "$W/.work/tmp/measure/wlprobe.XXXXXX")
gpid=
cleanup() {
  if [ -n "$gpid" ]; then kill "$gpid" 2>/dev/null || true; wait "$gpid" 2>/dev/null || true; fi
  rm -rf "$run"
}
trap cleanup EXIT
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh http_transport.xsh prefix_cache.xsh; do
  cp "$W/xinfer/$f" "$run/"
done
cp "$W/xinfer/policy/admission.xsh" "$W/xinfer/policy/memory.xsh" "$W/xinfer/policy/blocks.xsh" "$run/"
cp "$W/xinfer/native/serve_glimmer.xsh" "$run/"
python3 -B "$W/.work/tmp/instrument_wl.py" "$run"
cp "$X6/hf/config.json" "$X6/hf/tokenizer.json" "$run/"
cd "$run"
export DYLD_LIBRARY_PATH="$K/mlx/lib" XSH_PREPARED_CACHE=off
"$K/xsh/target/release/xsht" check serve_glimmer.xsh
echo "== probe start $(date -u +%FT%TZ) load=$(/usr/sbin/sysctl -n vm.loadavg)" >> "$OUT/queue.log"
sh "$W/xinfer/native/rss_guard.sh" "${XINFER_GUARD_MB:-28672}" "$OUT/peak.kb" \
  /usr/bin/env DYLD_LIBRARY_PATH="$K/mlx/lib" XSH_PREPARED_CACHE=off \
  "$K/xsh/target/release/xsh" serve_glimmer.xsh gpu "$X6/model" "$PORT" 100000000 100000000 2048 8 "${XINFER_CACHE_BLOCK:-512}" 512 "${XINFER_HOT_MB:-4096}" 4 \
  > "$OUT/server.log" 2>&1 &
gpid=$!
i=0; ready=0
while [ "$i" -lt 300 ]; do
  if grep -q '^READY' "$OUT/server.log" 2>/dev/null; then ready=1; break; fi
  if ! kill -0 "$gpid" 2>/dev/null; then echo "server exited early" >&2; tail -20 "$OUT/server.log" >&2; exit 1; fi
  i=$((i + 1)); sleep 1
done
[ "$ready" -eq 1 ] || { echo "not ready" >&2; exit 1; }
server_pid=$(pgrep -P "$gpid" 2>/dev/null | head -n 1 || true)
/opt/homebrew/bin/python3 -B "$EV/2027-01-02-xinfer-workload-run.py" \
  --base-url "http://127.0.0.1:$PORT" --model "Muse-Glimmer-1.5-30B-oQ4e" \
  --tasks-file "$TASKS" --out "$OUT" --label "xinfer-wlprobe" \
  --n 4 --wall-seconds "$WALL" \
  --server-pid "${server_pid:-0}" --peak-rss-file "$OUT/peak.kb" \
  --toolbin "$K/xsh/target/release" --tool-lib "$K/mlx/lib" > "$OUT/run.log" 2>&1 || true
kill "$gpid" 2>/dev/null || true
wait "$gpid" 2>/dev/null || true
gpid=
echo "== probe end $(date -u +%FT%TZ) load=$(/usr/sbin/sysctl -n vm.loadavg)" >> "$OUT/queue.log"
/opt/homebrew/bin/python3 -B "$EV/2027-01-02-xinfer-prefill-dashboard.py" "$OUT" > "$OUT/dashboard.txt"
cat "$OUT/dashboard.txt"
echo WL_PROBE_DONE >> "$OUT/queue.log"
