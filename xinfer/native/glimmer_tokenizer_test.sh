#!/bin/sh
set -eu
work=$PWD/.work/tmp/xinfer-native
bin=$work/xsh/target/debug
test -x "$bin/xsh" || { echo 'Run make xinfer-native-setup first' >&2; exit 1; }
test -x "$bin/xsht" || { echo 'Run make xinfer-native-setup first' >&2; exit 1; }
tok=${XINFER_GLIMMER_TOKENIZER:-"$HOME/repos/lab/.work/tmp/x6/hf/tokenizer.json"}
vectors=$PWD/xinfer/native/glimmer_tokenizer_vectors.json
oracle=$PWD/xinfer/native/glimmer_tokenizer_oracle.py
test -f "$tok" || { echo "missing tokenizer: $tok" >&2; exit 1; }
test -f "$oracle" || { echo "missing oracle: $oracle" >&2; exit 1; }
mode=${1:-vectors}
if [ "$mode" != fuzz ]; then
  test -f "$vectors" || { echo "missing vectors: $vectors" >&2; exit 1; }
fi
export TMPDIR="$PWD/.work/tmp"
run=$(mktemp -d "$TMPDIR/glimmer-tokenizer.XXXXXXXX")
trap 'rm -r "$run"' EXIT
interrupt_check() {
  trap - EXIT "$1"
  rm -r "$run"
  kill -s "$1" "$$"
}
trap 'interrupt_check HUP' HUP
trap 'interrupt_check INT' INT
trap 'interrupt_check TERM' TERM
cp xinfer/tokenizer.xsh "$run"
cp xinfer/glimmer_unicode.xsh "$run"
cp xinfer/native/glimmer_tokenizer_test.xsh "$run"
cp "$tok" "$run/tokenizer.json"
if [ "$mode" = fuzz ]; then
  seed=${2:-12345}
  count=${3:-400}
  py=${XINFER_GLIMMER_PYTHON:-"$HOME/repos/lab/.work/tmp/x6/venv-oracle/bin/python"}
  test -x "$py" || { echo "missing oracle python: $py" >&2; exit 1; }
  "$py" -B "$oracle" fuzz "$tok" "$seed" "$count" "$run/glimmer_tokenizer_vectors.json"
else
  cp "$vectors" "$run/glimmer_tokenizer_vectors.json"
fi
cd "$run"
export DYLD_LIBRARY_PATH="$work/mlx/lib"
export XSH_PREPARED_CACHE=off
"$bin/xsht" check tokenizer.xsh
"$bin/xsht" check glimmer_unicode.xsh
"$bin/xsht" check glimmer_tokenizer_test.xsh
"$bin/xsh" glimmer_tokenizer_test.xsh > actual
python3 -B "$oracle" check actual glimmer_tokenizer_vectors.json
