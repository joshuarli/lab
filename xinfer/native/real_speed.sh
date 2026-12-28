#!/bin/sh
set -eu
sysctl_bin=$(command -v sysctl 2>/dev/null || echo /usr/sbin/sysctl)
# Manual: time xinfer and plain MLX on the pinned checkpoint. Serialized: one GPU job.
# usage: real_speed.sh {xinfer|bf16|f32} OUT
arm=$1
out=$2
case "$out" in
  /*) ;;
  *) out="$PWD/$out" ;;
esac
root=$PWD
model=${XINFER_GLIMMER_MODEL:-"$root/.work/tmp/x6/model"}
meta=${XINFER_GLIMMER_METADATA:-"$root/.work/tmp/x6/hf"}
python=${XINFER_ORACLE_PYTHON:-"$root/.work/tmp/x6/venv-oracle/bin/python"}
level=$("$sysctl_bin" -n kern.memorystatus_vm_pressure_level 2>/dev/null || echo 1)
free_line=$(memory_pressure | tail -1)
echo "memory_pressure_level=$level $free_line"
if [ "$level" -ge 4 ] 2>/dev/null; then echo "memory pressure level $level (critical); stopping" >&2; exit 1; fi
work=$root/.work/tmp/xinfer-native
bin=$work/xsh/target/release
export TMPDIR="$root/.work/tmp"
run=$(mktemp -d "$TMPDIR/real-speed.XXXXXXXX")
trap 'rm -r "$run"' EXIT
if [ -n "${SPEED_ONLY:-}" ]; then
  "$python" -B xinfer/native/glimmer_real_speed.py cases "$run/cases.json" "$SPEED_ONLY"
else
  "$python" -B xinfer/native/glimmer_real_speed.py cases "$run/cases.json"
fi
cap_mb=${XINFER_RSS_CAP_MB:-24576}
if [ "$arm" != xinfer ]; then
  sh "$root/xinfer/native/rss_guard.sh" "$cap_mb" "$run/peak_rss_kb" \
    "$python" -B xinfer/native/glimmer_real_speed.py mlx "$run/cases.json" "$out" "$model" "$meta" "$arm"
  peak_kb=$(cat "$run/peak_rss_kb")
  echo "memory peak_rss_mb=$((peak_kb / 1024)) cap_mb=$cap_mb"
  exit
fi
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh; do
  cp "xinfer/$f" "$run/$f"
done
cp xinfer/policy/admission.xsh xinfer/native/real_speed.xsh "$run/"
cp xinfer/policy/memory.xsh "$run/"
cp xinfer/native/glimmer_real_receipts.json "$run/receipts.json"
cp "$meta/config.json" "$meta/tokenizer.json" "$run/"
export DYLD_LIBRARY_PATH="$work/mlx/lib"
export XSH_PREPARED_CACHE=off
cd "$run"
"$bin/xsht" check real_speed.xsh
sh "$root/xinfer/native/rss_guard.sh" "$cap_mb" "$run/peak_rss_kb" \
  /usr/bin/env DYLD_LIBRARY_PATH="$work/mlx/lib" "$bin/xsh" real_speed.xsh gpu "$model" > actual.jsonl
peak_kb=$(cat "$run/peak_rss_kb")
echo "memory peak_rss_mb=$((peak_kb / 1024)) cap_mb=$cap_mb"
cp actual.jsonl "$out"
