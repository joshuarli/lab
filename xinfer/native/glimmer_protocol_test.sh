#!/bin/sh
set -eu
work=$PWD/.work/tmp/xinfer-native
bin=$work/xsh/target/release
test -x "$bin/xsh" || { echo 'Run make xinfer-native-setup first' >&2; exit 1; }
meta=${XINFER_GLIMMER_METADATA:-"$PWD/.work/tmp/x6/hf"}
vectors=$PWD/xinfer/native/glimmer_protocol_vectors.json
oracle=$PWD/xinfer/native/glimmer_protocol_oracle.py
test -f "$meta/config.json" || { echo "missing pinned metadata: $meta" >&2; exit 1; }
test -f "$meta/tokenizer.json" || { echo "missing pinned metadata: $meta" >&2; exit 1; }
test -f "$vectors" || { echo "missing vectors: $vectors" >&2; exit 1; }
export TMPDIR="$PWD/.work/tmp"
run=$(mktemp -d "$TMPDIR/glimmer-protocol.XXXXXXXX")
trap 'rm -r "$run"' EXIT
interrupt_check() {
  trap - EXIT "$1"
  rm -r "$run"
  kill -s "$1" "$$"
}
trap 'interrupt_check HUP' HUP
trap 'interrupt_check INT' INT
trap 'interrupt_check TERM' TERM
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh; do
  cp "xinfer/$f" "$run/$f"
done
cp xinfer/policy/admission.xsh "$run/admission.xsh"
cp xinfer/policy/memory.xsh "$run/memory.xsh"
cp xinfer/native/glimmer_protocol_test.xsh "$run/glimmer_protocol_test.xsh"
cp xinfer/fixtures/glimmer-protocol-bodies.json "$run/glimmer_protocol_bodies.json"
cp "$vectors" "$run/glimmer_protocol_vectors.json"
cp "$meta/config.json" "$run/config.json"
cp "$meta/tokenizer.json" "$run/tokenizer.json"
cd "$run"
export DYLD_LIBRARY_PATH="$work/mlx/lib"
export XSH_PREPARED_CACHE=off
"$bin/xsht" check server.xsh
"$bin/xsht" check glimmer_protocol_test.xsh
"$bin/xsh" glimmer_protocol_test.xsh > actual
python3 -B "$oracle" check actual glimmer_protocol_vectors.json
