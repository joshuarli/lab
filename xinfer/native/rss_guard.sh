#!/bin/sh
set -eu
# Run a command while sampling its physical footprint; abort above the cap and record the peak.
# macOS `ps -o rss` counts only resident pages: a compressed process looks tiny (a 128K prefill
# sampled 80 MB RSS at a 55 GB footprint while the host swapped). `footprint -p` reports
# phys_footprint, including compressed pages, so it is the sampled quantity on macOS; ps RSS is
# the fallback elsewhere.
# usage: rss_guard.sh CAP_MB PEAK_KB_FILE CMD [ARG...]
cap_mb=$1
peak_file=$2
shift 2
cap_kb=$((cap_mb * 1024))

footprint_kb() {
  footprint -p "$1" 2>/dev/null | awk '
    $1 == "phys_footprint:" {
      value = $2
      unit = $3
      gsub(/,/, "", value)
      if (unit == "GB") value = value * 1024 * 1024
      else if (unit == "MB") value = value * 1024
      else if (unit == "bytes") value = value / 1024
      printf "%d\n", value
      exit
    }' 2>/dev/null || true
}

sample_kb() {
  kb=$(footprint_kb "$1")
  if [ -z "$kb" ]; then
    kb=$(ps -o rss= -p "$1" 2>/dev/null | tr -d ' ' || true)
  fi
  printf '%s' "$kb"
}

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
  rss=$(sample_kb "$child")
  if [ -n "$rss" ] && [ "$rss" -gt "$peak" ] 2>/dev/null; then
    peak=$rss
  fi
  if [ -n "$rss" ] && [ "$rss" -gt "$cap_kb" ] 2>/dev/null; then
    capped=1
    echo "rss guard: pid $child footprint ${rss}kB exceeded cap ${cap_mb}MB; aborting" >&2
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
