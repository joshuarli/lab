#!/bin/sh
# m1-max only (macOS): wraps the two m1-max arm scripts and logs /usr/sbin/sysctl vm.loadavg.
# LABS-17 matched pair queue on m1-max: xinfer arm then oMLX 0.8.8 arm in one
# protected window. One GPU arm at a time; each arm runs the same harness.
# usage: xinfer-workload-queue.sh OUTDIR [XINFER_PORT] [OMLX_PORT]
# env: XINFER_WORKLOAD_WALL, XINFER_WORKLOAD_N, XINFER_WORKTREE.
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
EV=$(cd "$(dirname "$0")" && pwd)
OUT=$1
XPORT=${2:-8077}
OPORT=${3:-8010}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
qlog="$OUT/queue.log"
load() { /usr/sbin/sysctl -n vm.loadavg 2>/dev/null || printf 'load-unavailable\n'; }
stamp() { date -u +%FT%TZ; }
trap 'exit 130' INT
trap 'exit 143' TERM HUP
step() {
  name=$1; shift
  now=$(stamp); lv=$(load)
  printf '== %s start %s load %s\n' "$name" "$now" "$lv" >> "$qlog"
  "$@" >> "$OUT/$name.log" 2>&1
  rc=$?
  now=$(stamp); lv=$(load)
  printf '== %s rc=%s end %s load %s\n' "$name" "$rc" "$now" "$lv" >> "$qlog"
  return "$rc"
}
now=$(stamp); lv=$(load)
printf 'QUEUE_START %s wall=%s n=%s load %s\n' "$now" "${XINFER_WORKLOAD_WALL:-1200}" "${XINFER_WORKLOAD_N:-4}" "$lv" >> "$qlog"
if ! step xinfer sh "$EV/2027-01-02-xinfer-workload-xinfer.sh" "$OUT/xinfer" "$XPORT"; then
  printf 'xinfer arm failed; continuing to the oMLX arm\n' >> "$qlog"
fi
if ! step omlx sh "$EV/2027-01-02-xinfer-workload-omlx.sh" "$OUT/omlx" "$OPORT"; then
  printf 'omlx arm failed\n' >> "$qlog"
fi
now=$(stamp); lv=$(load)
printf 'QUEUE_DONE %s load %s\n' "$now" "$lv" >> "$qlog"
