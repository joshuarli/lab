#!/bin/sh
set -eu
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
pressure=$(sysctl -n vm.memory_pressure 2>/dev/null || echo 0)
echo "memory_pressure=$pressure"
if [ "$pressure" -gt 1 ] 2>/dev/null; then echo "memory pressure $pressure; stopping" >&2; exit 1; fi
memory_pressure | tail -1 || true
work=$root/.work/tmp/xinfer-native
bin=$work/xsh/target/release
export TMPDIR="$root/.work/tmp"
run=$(mktemp -d "$TMPDIR/real-speed.XXXXXXXX")
trap 'rm -r "$run"' EXIT
"$python" -B xinfer/native/glimmer_real_speed.py cases "$run/cases.json"
if [ "$arm" != xinfer ]; then
  "$python" -B xinfer/native/glimmer_real_speed.py mlx "$run/cases.json" "$out" "$model" "$meta" "$arm"
  exit
fi
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh; do
  cp "xinfer/$f" "$run/$f"
done
cp xinfer/policy/admission.xsh xinfer/native/real_speed.xsh "$run/"
cp xinfer/native/glimmer_real_receipts.json "$run/receipts.json"
cp "$meta/config.json" "$meta/tokenizer.json" "$run/"
export DYLD_LIBRARY_PATH="$work/mlx/lib"
export XSH_PREPARED_CACHE=off
cd "$run"
"$bin/xsht" check real_speed.xsh
"$bin/xsh" real_speed.xsh gpu "$model" > actual.jsonl
cp actual.jsonl "$out"
