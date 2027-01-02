#!/bin/sh
# m1-max only (macOS): uses /opt/homebrew/bin/python3, /usr/sbin/sysctl, /usr/bin/sandbox-exec and ~/.omlx.
# LABS-17 matched oMLX 0.8.8 control arm on m1-max (GPU): same flags as the
# LABS-16 reference runs, same model and the exact same workload harness and
# independent grader invocation as the xinfer arm.
# usage: xinfer-workload-omlx.sh OUTDIR [PORT]
# env: XINFER_WORKLOAD_WALL (default 1200 s), XINFER_WORKLOAD_N (default 4),
#      XINFER_WORKTREE (checkout with .work/tmp/xinfer-native kit).
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
EV=$(cd "$(dirname "$0")" && pwd)
W=${XINFER_WORKTREE:-/Users/josh/repos/lab/.work/wt/xinfer-levers}
K=${XINFER_KIT:-$W/.work/tmp/xinfer-native}
OUTDIR=$1
PORT=${2:-8010}
WALL=${XINFER_WORKLOAD_WALL:-1200}
N=${XINFER_WORKLOAD_N:-4}
MODEL="Muse-Glimmer-1.5-30B-oQ4e"
TASKS="$EV/2027-01-02-xinfer-workload-tasks.json"
export TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1 PYTHONNOUSERSITE=1
STATE="$HOME/.omlx"
BIN="$STATE/builds/5a4b22628d5b209bab020c29ee951bf2add16c44/bin/omlx"
mkdir -p "$OUTDIR" "$STATE/cache" "$STATE/logs"
OUTDIR=$(cd "$OUTDIR" && pwd)
if [ -e "$OUTDIR/run.json" ]; then printf 'refusing existing %s/run.json\n' "$OUTDIR" >&2; exit 1; fi
gpid=
load_now() { /usr/sbin/sysctl -n vm.loadavg 2>/dev/null || true; }
note() { now=$(date -u +%FT%TZ); lv=$(load_now); printf '%s\n' "$now $1 load=$lv" >> "$2"; }
cleanup() {
  if [ -n "$gpid" ]; then kill "$gpid" 2>/dev/null || true; wait "$gpid" 2>/dev/null || true; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP
cd "$STATE"
note "omlx start" "$OUTDIR/load.log"
sh "$W/xinfer/native/rss_guard.sh" "${XINFER_GUARD_MB:-24576}" "$OUTDIR/server-peak.kb" \
  "$BIN" serve --base-path "$STATE" --model-dir "$STATE/models" \
  --host 127.0.0.1 --port "$PORT" --memory-guard-gb 64 \
  --max-concurrent-requests 4 --hot-cache-max-size "${OMLX_HOT_GB:-4}GB" \
  --paged-ssd-cache-dir "$STATE/cache" --paged-ssd-cache-max-size 32GB \
  --headless --no-hf-cache > "$OUTDIR/server.log" 2>&1 &
gpid=$!
i=0; ready=0
while [ "$i" -lt 300 ]; do
  if curl -fsS --max-time 2 "http://127.0.0.1:$PORT/v1/models" >/dev/null 2>&1; then ready=1; break; fi
  if ! kill -0 "$gpid" 2>/dev/null; then printf 'omlx server exited early\n' >&2; tail -20 "$OUTDIR/server.log" >&2; exit 1; fi
  i=$((i + 1)); sleep 1
done
if [ "$ready" -ne 1 ]; then printf 'omlx not ready in 300s\n' >&2; tail -20 "$OUTDIR/server.log" >&2; exit 1; fi
server_pid=$(pgrep -P "$gpid" 2>/dev/null | head -n 1 || true)
lv=$(load_now)
printf 'omlx ready port=%s server_pid=%s load=%s\n' "$PORT" "${server_pid:-?}" "$lv"
/opt/homebrew/bin/python3 -B "$EV/2027-01-02-xinfer-workload-run.py" \
  --base-url "http://127.0.0.1:$PORT" --model "$MODEL" \
  --tasks-file "$TASKS" --out "$OUTDIR" --label "omlx-0.8.8-hot4g" \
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
note "omlx end" "$OUTDIR/load.log"
