#!/bin/sh
set -eu
dev=${1:-cpu}
case "$dev" in
  cpu|gpu) ;;
  *) echo "usage: stage5.sh cpu|gpu" >&2; exit 2 ;;
esac
work=$PWD/.work/tmp/xinfer-native
bin=$work/xsh/target/release
test -s "$work/built" || { echo 'Run make xinfer-native-setup first' >&2; exit 1; }
shasum -a 256 -c "$work/built"
oracle=$PWD/xinfer/native/stage5_oracle.py
export TMPDIR="$PWD/.work/tmp"
run=$(mktemp -d "$TMPDIR/tensor-stage5.XXXXXXXX")
trap 'rm -r "$run"' EXIT
interrupt_check() {
  trap - EXIT "$1"
  rm -r "$run"
  kill -s "$1" "$$"
}
trap 'interrupt_check HUP' HUP
trap 'interrupt_check INT' INT
trap 'interrupt_check TERM' TERM
cp xinfer/native/stage5.xsh "$run"
cp xinfer/server.xsh "$run"
cp xinfer/prefix_cache.xsh "$run"
cp xinfer/glimmer.xsh "$run"
cp xinfer/tokenizer.xsh "$run"
cp xinfer/glimmer_unicode.xsh "$run"
cp xinfer/generation.xsh "$run"
cp xinfer/policy/admission.xsh "$run"
cp xinfer/policy/memory.xsh "$run"
cp xinfer/policy/blocks.xsh "$run"
cp xinfer/glimmer_template.xsh "$run"
cp xinfer/wire_json.xsh "$run"
python3 -B "$oracle" prepare "$run"
cd "$run"
isolated() {
  timeout 240 /usr/bin/sandbox-exec -D USER="$HOME" -D KIT="$work" -D RUN="$run" -p '
    (version 1)
    (allow default)
    (deny network*)
    (deny process-fork)
    (deny file-write*)
    (allow file-write* (subpath (param "RUN")))
    (deny file-read-data (subpath (param "USER")))
    (allow file-read-data (subpath (param "KIT")) (subpath (param "RUN")))
    (deny process-exec)
    (allow process-exec (literal "/usr/bin/env") (subpath (param "KIT")))
  ' /usr/bin/env -i HOME="$run" TMPDIR="$run" XSH_PREPARED_CACHE=off DYLD_LIBRARY_PATH="$work/mlx/lib" "$@"
}
isolated "$bin/xsht" check server.xsh
isolated "$bin/xsht" check prefix_cache.xsh
isolated "$bin/xsht" check stage5.xsh
isolated "$bin/xsh" stage5.xsh "$dev" > actual
python3 -B "$oracle" check actual "$dev"
