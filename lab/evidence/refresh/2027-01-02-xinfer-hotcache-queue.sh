#!/bin/sh
# Serialized m1-max queue for the LABS-16 hot-cache window (one GPU arm at a time).
# usage: queue.sh OUTDIR
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
W=/Users/josh/repos/lab/.work/wt/xinfer-levers
EV=$W/lab/evidence/refresh
OUTDIR=$1
mkdir -p "$OUTDIR"
OUTDIR=$(cd "$OUTDIR" && pwd)
qlog="$OUTDIR/queue.log"
step() {
  name=$1; shift
  echo "== $name start $(date -u +%T) load $(/usr/sbin/sysctl -n vm.loadavg)" >> "$qlog"
  rc=0
  "$@" >> "$OUTDIR/$name.log" 2>&1 || rc=$?
  echo "== $name rc=$rc end $(date -u +%T) load $(/usr/sbin/sysctl -n vm.loadavg)" >> "$qlog"
  return $rc
}
set +e
step warm-b64-hot4096-2k sh "$EV/2027-01-02-xinfer-hotcache-warm.sh" 64 512 4096 140 8 "$OUTDIR" 8077
step warm-b64-hot4096-16k sh "$EV/2027-01-02-xinfer-hotcache-warm.sh" 64 512 4096 1080 8 "$OUTDIR" 8077
step warm-b512-hot4096-2k sh "$EV/2027-01-02-xinfer-hotcache-warm.sh" 512 64 4096 140 8 "$OUTDIR" 8078
step warm-b512-hot4096-16k sh "$EV/2027-01-02-xinfer-hotcache-warm.sh" 512 64 4096 1080 8 "$OUTDIR" 8078
step warm-b64-hot0-2k sh "$EV/2027-01-02-xinfer-hotcache-warm.sh" 64 512 0 140 8 "$OUTDIR" 8079
step warm-b64-hot0-16k sh "$EV/2027-01-02-xinfer-hotcache-warm.sh" 64 512 0 1080 8 "$OUTDIR" 8079
step conc-hot4096 sh "$EV/2027-01-02-xinfer-hotcache-conc.sh" 4096 "$OUTDIR" 8080
step conc-hot0 sh "$EV/2027-01-02-xinfer-hotcache-conc.sh" 0 "$OUTDIR" 8080
step omlx sh "$EV/2027-01-02-xinfer-hotcache-omlx.sh" "$OUTDIR"
echo "QUEUE_DONE $(date -u +%T)" >> "$qlog"
