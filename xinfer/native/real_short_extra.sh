#!/bin/sh
set -eu
# Manual XINF-6 follow-up real session: 8-token stream, 80-token tool call, cancel (the main real_short.sh now also covers these).
device=${1:-gpu}
mode=${2:-full}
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
run=$(mktemp -d "$TMPDIR/real-short-extra.XXXXXXXX")
trap 'rm -r "$run"' EXIT
interrupt_check() {
  trap - EXIT "$1"
  rm -r "$run"
  kill -s "$1" "$$"
}
trap 'interrupt_check HUP' HUP
trap 'interrupt_check INT' INT
trap 'interrupt_check TERM' TERM
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh prefix_cache.xsh; do
  cp "xinfer/$f" "$run/$f"
done
cp xinfer/policy/admission.xsh xinfer/policy/blocks.xsh xinfer/policy/memory.xsh "$run/"
cp xinfer/native/real_short_extra.xsh "$run/real_short_extra.xsh"
cp xinfer/fixtures/glimmer-real-cases.json "$run/cases.json"
cp xinfer/native/glimmer_real_receipts.json "$run/receipts.json"
cp "$meta/config.json" "$meta/tokenizer.json" "$run/"
cd "$run"
export DYLD_LIBRARY_PATH="$work/mlx/lib"
export XSH_PREPARED_CACHE=off
"$bin/xsht" check real_short_extra.xsh
"$bin/xsh" real_short_extra.xsh "$device" "$model" "$mode" > actual.jsonl 2> errors.txt || { cat errors.txt >&2; exit 1; }
cp actual.jsonl "$root/.work/tmp/xinfer-real-short-extra.jsonl"
cd "$root"
echo "extra transcript saved: $(wc -l < .work/tmp/xinfer-real-short-extra.jsonl) rows"
