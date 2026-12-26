#!/bin/sh
set -eu
# Manual XINF-6 real-checkpoint manual session (Metal). Serialized: one GPU job.
device=${1:-gpu}
model=${XINFER_GLIMMER_MODEL:-"$HOME/repos/lab/.work/tmp/x6/model"}
meta=${XINFER_GLIMMER_METADATA:-"$HOME/repos/lab/.work/tmp/x6/hf"}
root=$PWD
work=$root/.work/tmp/xinfer-native
bin=$work/xsh/target/debug
test -x "$bin/xsh" || { echo 'Run make xinfer-native-setup first' >&2; exit 1; }
test -d "$model" || { echo "missing checkpoint: $model" >&2; exit 1; }
test -f "$meta/tokenizer.json" || { echo "missing metadata: $meta" >&2; exit 1; }
python3 -B xinfer/native/glimmer_pin_verify.py "$model"
export TMPDIR="$root/.work/tmp"
run=$(mktemp -d "$TMPDIR/real-manual.XXXXXXXX")
trap 'rm -r "$run"' EXIT
for f in server.xsh tokenizer.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh prefix_cache.xsh; do
  cp "xinfer/$f" "$run/$f"
done
cp xinfer/policy/admission.xsh xinfer/policy/blocks.xsh "$run/"
cp xinfer/native/real_manual.xsh "$run/real_manual.xsh"
cp xinfer/fixtures/glimmer-real-cases.json "$run/cases.json"
cp xinfer/fixtures/glimmer-real-sealed.json "$run/sealed.json"
cp xinfer/native/glimmer_real_receipts.json "$run/receipts.json"
cp xinfer/native/glimmer_real_sealed_receipts.json "$run/sealed_receipts.json"
cp "$meta/config.json" "$meta/tokenizer.json" "$run/"
mkdir "$run/ssd"
cd "$run"
export DYLD_LIBRARY_PATH="$work/mlx/lib"
export XSH_PREPARED_CACHE=off
"$bin/xsht" check real_manual.xsh
swap_before=$(sysctl -n vm.swapusage)
"$bin/xsh" real_manual.xsh "$device" "$model" > actual.jsonl 2> errors.txt &
pid=$!
peak=0
while kill -0 "$pid" 2>/dev/null; do
  rss=$(ps -o rss= -p "$pid" 2>/dev/null | tr -d ' ' || true)
  if [ -n "$rss" ] && [ "$rss" -gt "$peak" ] 2>/dev/null; then peak=$rss; fi
  sleep 2
done
wait "$pid" || { cat errors.txt >&2; exit 1; }
swap_after=$(sysctl -n vm.swapusage)
pressure=$(memory_pressure | tail -1)
echo "memory peak_rss_mb=$((peak / 1024)) swap_before=\"$swap_before\" swap_after=\"$swap_after\" pressure=\"$pressure\"" > memory.txt
cp actual.jsonl "$root/.work/tmp/xinfer-real-manual.jsonl"
cp memory.txt "$root/.work/tmp/xinfer-real-manual.memory.txt"
cd "$root"
cat .work/tmp/xinfer-real-manual.memory.txt
python3 -B xinfer/native/glimmer_real_manual_oracle.py check .work/tmp/xinfer-real-manual.jsonl xinfer/native/glimmer_real_receipts.json xinfer/native/glimmer_real_sealed_receipts.json
