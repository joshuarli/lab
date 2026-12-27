#!/bin/sh
# run-private.sh fresh-result-dir protocol cwd-module-root executable [args...]
set -eu
test "$#" -ge 4
out=$(realpath -m "$1"); input=$(realpath "$2"); module=$(realpath "$3"); shift 3
test ! -e "$out"
mkdir -p "$out/home" "$out/tmp" "$out/cache"
cd "$out"
setsid nice -n 10 timeout 120s env -u XSH_LAB14_PACKED_RECORDS -u XSH_LAB22_RECORD_TRACE XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$module" HOME="$out/home" TMPDIR="$out/tmp" XDG_CACHE_HOME="$out/cache" "$@" <"$input" >stdout 2>stderr &
pid=$!
guard=none
while kill -0 "$pid" 2>/dev/null; do
 avail=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
 if [ "$avail" -lt 1500000 ]; then
   guard="memory:$avail"
   kill -TERM -- "-$pid" 2>/dev/null || true
   sleep 1
   kill -KILL -- "-$pid" 2>/dev/null || true
   break
 fi
 sleep 1
done
status=0
wait "$pid" || status=$?
printf '%s\n' "$status" >status
printf '%s\n' "$guard" >guard
test "$status" = 0 && test "$guard" = none
