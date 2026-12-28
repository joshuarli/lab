#!/bin/sh
set -eu
# Run a command while sampling its RSS; abort above the cap and record the peak.
# usage: rss_guard.sh CAP_MB PEAK_KB_FILE CMD [ARG...]
cap_mb=$1
peak_file=$2
shift 2
cap_kb=$((cap_mb * 1024))
"$@" &
child=$!
peak=0
capped=0
cleanup() {
  if kill -0 "$child" 2>/dev/null; then
    kill -TERM "$child" 2>/dev/null || true
    sleep 1
    kill -KILL "$child" 2>/dev/null || true
  fi
  printf '%s\n' "$peak" > "$peak_file" 2>/dev/null || true
}
trap 'cleanup; exit 143' TERM INT HUP
while kill -0 "$child" 2>/dev/null; do
  rss=$(ps -o rss= -p "$child" 2>/dev/null | tr -d ' ' || true)
  if [ -n "$rss" ] && [ "$rss" -gt "$peak" ] 2>/dev/null; then
    peak=$rss
  fi
  if [ -n "$rss" ] && [ "$rss" -gt "$cap_kb" ] 2>/dev/null; then
    capped=1
    echo "rss guard: pid $child rss ${rss}kB exceeded cap ${cap_mb}MB; aborting" >&2
    cleanup
    break
  fi
  sleep 0.5
done
rc=0
wait "$child" 2>/dev/null || rc=$?
printf '%s\n' "$peak" > "$peak_file"
if [ "$capped" = 1 ]; then
  exit 137
fi
exit "$rc"
