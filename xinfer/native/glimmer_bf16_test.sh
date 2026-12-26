#!/bin/sh
set -eu
kit=${XINFER_NATIVE_KIT:-"$PWD/.work/tmp/xinfer-native"}
check_python=${CHECK_PYTHON:-python3}
bin=$kit/xsh/target/release
test -x "$bin/xsh" || { echo "missing xsh at $bin" >&2; exit 1; }
test -x "$bin/xsht" || { echo "missing xsht at $bin" >&2; exit 1; }
orig=$PWD
export TMPDIR="$orig/.work/tmp"
mkdir -p "$TMPDIR"
run=$(mktemp -d "$TMPDIR/glimmer-bf16.XXXXXXXX")
trap 'rm -r "$run"' EXIT
interrupt_check() {
  trap - EXIT "$1"
  rm -r "$run"
  kill -s "$1" "$$"
}
trap 'interrupt_check HUP' HUP
trap 'interrupt_check INT' INT
trap 'interrupt_check TERM' TERM
cp xinfer/glimmer.xsh xinfer/generation.xsh xinfer/glimmer_unicode.xsh "$run/"
cp xinfer/native/glimmer_bf16_test.xsh "$run/"
cp xinfer/fixtures/mini-a-bf16.json xinfer/fixtures/mini-a-bf16.safetensors "$run/"
cp xinfer/native/glimmer_bf16_oracle.json "$run/oracle.json"
cd "$run"
isolated() {
  timeout 20 /usr/bin/sandbox-exec -D USER="$HOME" -D KIT="$kit" -D RUN="$run" -p '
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
  ' /usr/bin/env -i HOME="$run" TMPDIR="$run" XSH_PREPARED_CACHE=off DYLD_LIBRARY_PATH="$kit/mlx/lib" "$@"
}
isolated "$bin/xsht" check glimmer_bf16_test.xsh
isolated "$bin/xsh" glimmer_bf16_test.xsh > actual.json
"$check_python" -B "$orig/xinfer/native/glimmer_bf16_oracle.py" "$run/oracle.json" "$run/actual.json"
