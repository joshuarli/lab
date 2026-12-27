#!/bin/sh
# Independent exact existing GNU B emitter package-only refusal check.
set -eu
test "$#" = 2
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
bin=$(realpath "$1")
work=$(realpath -m "$2")
test ! -e "$work"
test "$(sha256sum "$bin" | cut -d' ' -f1)" = f26a7dcd3a878a8ab6e90c539bca105bc9f81be816e72c25dd77d63ded7ba73d
mkdir -p "$work/package"
cp "$here/nested-store-effects.xsh" "$work"
status=0
nice -n 10 timeout 60 env XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$work" "$bin" package "$work/nested-store-effects.xsh" "$work/package" > "$work/package.stdout" 2> "$work/package.stderr" || status=$?
test "$status" = 1
cmp "$work/package.stdout" "$here/receipts/baseline-b-package.stdout"
sed 's|^native-lex: .*nested-store-effects.xsh:|native-lex: <FIXTURE>/nested-store-effects.xsh:|' "$work/package.stderr" > "$work/package.normalized"
cmp "$work/package.normalized" "$here/receipts/baseline-b-package.stderr"
test ! -e "$work/package/compiled.rs"
test ! -e "$work/package/image"
echo 'LAB23 existing B: all 11 reference roots refused; no native package emitted'
