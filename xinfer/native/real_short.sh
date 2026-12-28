#!/bin/sh
set -eu
# Manual XINF-6 real-checkpoint short session (Metal). Serialized: one GPU job.
device=${1:-gpu}
model=${XINFER_GLIMMER_MODEL:-"$PWD/.work/tmp/x6/model"}
meta=${XINFER_GLIMMER_METADATA:-"$PWD/.work/tmp/x6/hf"}
root=$PWD
work=$root/.work/tmp/xinfer-native
bin=$work/xsh/target/release
test -x "$bin/xsh" || { echo 'Run make xinfer-native-setup first' >&2; exit 1; }
test -d "$model" || { echo "missing checkpoint: $model" >&2; exit 1; }
test -f "$meta/tokenizer.json" || { echo "missing metadata: $meta" >&2; exit 1; }
python3 -B xinfer/native/glimmer_pin_verify.py "$model"
export TMPDIR="$root/.work/tmp"
run=$(mktemp -d "$TMPDIR/real-short.XXXXXXXX")
trap 'rm -r "$run"' EXIT
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh prefix_cache.xsh; do
  cp "xinfer/$f" "$run/$f"
done
cp xinfer/policy/admission.xsh xinfer/policy/blocks.xsh xinfer/policy/memory.xsh "$run/"
cp xinfer/native/real_short.xsh "$run/real_short.xsh"
cp xinfer/fixtures/glimmer-real-cases.json "$run/cases.json"
receipts=${XINFER_GLIMMER_RECEIPTS:-"$root/xinfer/native/glimmer_real_receipts.json"}
cp "$receipts" "$run/receipts.json"
cp "$meta/config.json" "$meta/tokenizer.json" "$run/"
cd "$run"
export DYLD_LIBRARY_PATH="$work/mlx/lib"
export XSH_PREPARED_CACHE=off
"$bin/xsht" check real_short.xsh
cap_mb=${XINFER_RSS_CAP_MB:-24576}
sh "$root/xinfer/native/rss_guard.sh" "$cap_mb" "$run/peak_rss_kb" \
  /usr/bin/env DYLD_LIBRARY_PATH="$work/mlx/lib" "$bin/xsh" real_short.xsh "$device" "$model" > actual.jsonl 2> errors.txt || { cat errors.txt >&2; exit 1; }
peak_kb=$(cat "$run/peak_rss_kb")
echo "memory peak_rss_mb=$((peak_kb / 1024)) cap_mb=$cap_mb"
cp actual.jsonl "$root/.work/tmp/xinfer-real-short.jsonl"
cd "$root"
python3 -B xinfer/native/glimmer_real_short_oracle.py .work/tmp/xinfer-real-short.jsonl "$receipts"
