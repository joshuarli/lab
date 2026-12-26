#!/bin/sh
set -eu
work=$PWD/.work/tmp/xinfer-native
bin=$work/xsh/target/release
test -s "$work/built" || { echo 'Run make xinfer-native-setup first' >&2; exit 1; }
shasum -a 256 -c "$work/built"
export TMPDIR="$PWD/.work/tmp"
run=$(mktemp -d "$TMPDIR/tensor.XXXXXXXX")
trap 'rm -r "$run"' EXIT
interrupt_check() {
  trap - EXIT "$1"
  rm -r "$run"
  kill -s "$1" "$$"
}
trap 'interrupt_check HUP' HUP
trap 'interrupt_check INT' INT
trap 'interrupt_check TERM' TERM
cp xinfer/native/witness.xsh "$run"
otool -L "$bin/xsh" > "$run/libs"
rg -q '^[[:space:]]+@rpath/libmlx\.dylib ' "$run/libs"
if rg -i 'python' "$run/libs"; then exit 1; else test "$?" = 1; fi
cd "$run"
isolated() {
  timeout 20 /usr/bin/sandbox-exec -D USER="$HOME" -D KIT="$work" -D RUN="$run" -p '
    (version 1)
    (allow default)
    (deny network*)
    (deny process-fork)
    (deny file-write*)
    (deny file-read-data (subpath (param "USER")))
    (allow file-read-data (subpath (param "KIT")) (subpath (param "RUN")))
    (deny process-exec)
    (allow process-exec (literal "/usr/bin/env") (subpath (param "KIT")))
  ' /usr/bin/env -i HOME="$run" XSH_PREPARED_CACHE=off DYLD_LIBRARY_PATH="$work/mlx/lib" "$@"
}
reject() {
  printf '%s\n' "$2" > invalid.xsh
  rc=0
  isolated "$bin/xsht" check --format json invalid.xsh > errors || rc=$?
  test "$rc" = 2
  code=$(jaq -ers 'if length == 1 then .[0].code else null end' errors)
  test "$code" = "$1"
}
isolated "$bin/xsht" check witness.xsh
reject check.type-mismatch 'tensor.eval(7)?'
reject check.type-mismatch 'let t: Tensor = {id: 1}'
reject check.pure-effect 'pure bad(t: Tensor) -> Result[Unit] { tensor.eval(t) }'
reject check.use-after-release 'let a = tensor.from_f32([1], [1.0], "cpu")?
tensor.close(a)?
tensor.eval(a)?'
isolated "$bin/xsh" witness.xsh > actual
diff -u - actual <<'EXPECTED'
tensor-pending
[4.0,0.0]
tensor-closed
[3.0,-1.0,2.0,33554432.0]
tensor-mismatch
tensor-count
tensor-shape
tensor-rank
tensor-size
tensor-nonfinite
tensor-nonfinite
tensor-closed
EXPECTED
printf '%s\n' '0/boundary/mlx-c-link passed' '0/boundary/xsh-tensor-lifetime passed'
