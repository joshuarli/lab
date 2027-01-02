#!/bin/sh
# m1-max only (macOS): uses /opt/homebrew/bin/python3, /usr/sbin/sysctl, /usr/bin/sandbox-exec and ~/.omlx.
# LABS-17 xinfer arm on m1-max (GPU): serve_glimmer + hot prefix cache (block 512 default,
# hot 4096 MB, 4 concurrent slots to match oMLX --max-concurrent-requests 4), then the
# sustained workload harness and the independent grader.
# usage: xinfer-workload-xinfer.sh OUTDIR [PORT]
# env: XINFER_WORKLOAD_WALL (default 1200 s), XINFER_WORKLOAD_N (default 4),
#      XINFER_WORKTREE (checkout with xinfer sources and .work/tmp kits).
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
EV=$(cd "$(dirname "$0")" && pwd)
W=${XINFER_WORKTREE:-/Users/josh/repos/lab/.work/wt/xinfer-levers}
K=${XINFER_KIT:-$W/.work/tmp/xinfer-native}
X6=${XINFER_X6:-/Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/x6}
OUTDIR=$1
PORT=${2:-8077}
WALL=${XINFER_WORKLOAD_WALL:-1200}
N=${XINFER_WORKLOAD_N:-4}
MODEL="Muse-Glimmer-1.5-30B-oQ4e"
TASKS="$EV/2027-01-02-xinfer-workload-tasks.json"
mkdir -p "$OUTDIR"
OUTDIR=$(cd "$OUTDIR" && pwd)
if [ -e "$OUTDIR/run.json" ]; then printf 'refusing existing %s/run.json\n' "$OUTDIR" >&2; exit 1; fi
mkdir -p "$W/.work/tmp/measure"
run=$(mktemp -d "$W/.work/tmp/measure/workload-xinfer.XXXXXX")
gpid=
load_now() { /usr/sbin/sysctl -n vm.loadavg 2>/dev/null || true; }
note() { now=$(date -u +%FT%TZ); lv=$(load_now); printf '%s\n' "$now $1 load=$lv" >> "$2"; }
cleanup() {
  if [ -n "$gpid" ]; then kill "$gpid" 2>/dev/null || true; wait "$gpid" 2>/dev/null || true; fi
  rm -rf "$run"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh http_transport.xsh prefix_cache.xsh; do
  cp "$W/xinfer/$f" "$run/"
done
cp "$W/xinfer/policy/admission.xsh" "$W/xinfer/policy/memory.xsh" "$W/xinfer/policy/blocks.xsh" "$run/"
cp "$W/xinfer/native/serve_glimmer.xsh" "$run/"
cp "$X6/hf/config.json" "$X6/hf/tokenizer.json" "$run/"
cd "$run"
export DYLD_LIBRARY_PATH="$K/mlx/lib" XSH_PREPARED_CACHE=off
"$K/xsh/target/release/xsht" check serve_glimmer.xsh
note "xinfer start" "$OUTDIR/load.log"
sh "$W/xinfer/native/rss_guard.sh" "${XINFER_GUARD_MB:-24576}" "$OUTDIR/server-peak.kb" \
  /usr/bin/env DYLD_LIBRARY_PATH="$K/mlx/lib" XSH_PREPARED_CACHE=off \
  "$K/xsh/target/release/xsh" serve_glimmer.xsh gpu "$X6/model" "$PORT" 100000000 100000000 2048 8 "${XINFER_CACHE_BLOCK:-512}" 512 "${XINFER_HOT_MB:-4096}" 4 \
  > "$OUTDIR/server.log" 2>&1 &
gpid=$!
i=0; ready=0
while [ "$i" -lt 300 ]; do
  if grep -q '^READY' "$OUTDIR/server.log" 2>/dev/null; then ready=1; break; fi
  if ! kill -0 "$gpid" 2>/dev/null; then printf 'xinfer server exited early\n' >&2; tail -20 "$OUTDIR/server.log" >&2; exit 1; fi
  i=$((i + 1)); sleep 1
done
if [ "$ready" -ne 1 ]; then printf 'xinfer not ready in 300s\n' >&2; tail -20 "$OUTDIR/server.log" >&2; exit 1; fi
server_pid=$(pgrep -P "$gpid" 2>/dev/null | head -n 1 || true)
lv=$(load_now)
printf 'xinfer ready port=%s server_pid=%s load=%s\n' "$PORT" "${server_pid:-?}" "$lv"
/opt/homebrew/bin/python3 -B "$EV/2027-01-02-xinfer-workload-run.py" \
  --base-url "http://127.0.0.1:$PORT" --model "$MODEL" \
  --tasks-file "$TASKS" --out "$OUTDIR" --label "xinfer-hot${XINFER_HOT_MB:-4096}-b${XINFER_CACHE_BLOCK:-512}-s4" \
  --n "$N" --wall-seconds "$WALL" \
  --server-pid "${server_pid:-0}" --peak-rss-file "$OUTDIR/server-peak.kb" \
  --toolbin "$K/xsh/target/release" --tool-lib "$K/mlx/lib"
kill "$gpid" 2>/dev/null || true
wait "$gpid" 2>/dev/null || true
gpid=
sleep 1
/opt/homebrew/bin/python3 -B "$EV/2027-01-02-xinfer-workload-grade.py" \
  --tasks-file "$TASKS" --workspaces "$OUTDIR/workspaces" --run "$OUTDIR/run.json" \
  --peak-rss-file "$OUTDIR/server-peak.kb" --out "$OUTDIR/grade.json" --backend native \
  --toolbin "$K/xsh/target/release" --tool-lib "$K/mlx/lib" --scratch "$OUTDIR/grade-scratch"
rm -rf "$OUTDIR/grade-scratch"
note "xinfer end" "$OUTDIR/load.log"
