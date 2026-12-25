#!/bin/sh
set -eu
kit=${XINFER_NATIVE_KIT:-/Users/josh/repos/lab/.work/tmp/xinfer-native}
check_python=${CHECK_PYTHON:-python3}
bin=$kit/xsh/target/debug
test -x "$bin/xsh" || { echo "missing xsh at $bin" >&2; exit 1; }
test -x "$bin/xsht" || { echo "missing xsht at $bin" >&2; exit 1; }
orig=$PWD
export TMPDIR="$orig/.work/tmp"
mkdir -p "$TMPDIR"
run=$(mktemp -d "$TMPDIR/glimmer-template.XXXXXXXX")
trap 'rm -r "$run"' EXIT
interrupt_check() {
  trap - EXIT "$1"
  rm -r "$run"
  kill -s "$1" "$$"
}
trap 'interrupt_check HUP' HUP
trap 'interrupt_check INT' INT
trap 'interrupt_check TERM' TERM
cp xinfer/glimmer_template.xsh "$run/"
cp xinfer/native/glimmer_template_test.xsh "$run/"
cp xinfer/native/glimmer_template_vectors.json "$run/"
cd "$run"
isolated() {
  /usr/bin/sandbox-exec -D USER="$HOME" -D KIT="$kit" -D RUN="$run" -p '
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
isolated "$bin/xsht" check glimmer_template.xsh
isolated "$bin/xsht" check glimmer_template_test.xsh
isolated "$bin/xsh" glimmer_template_test.xsh > actual.jsonl
"$check_python" -B "$orig/xinfer/native/glimmer_template_oracle.py" check \
  --vectors "$run/glimmer_template_vectors.json" "$run/actual.jsonl"
