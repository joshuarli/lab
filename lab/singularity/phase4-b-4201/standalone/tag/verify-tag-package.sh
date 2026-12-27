#!/bin/sh
# Fast package-only admission gate using the actual candidate translator.
# Usage: verify-tag-package.sh /path/to/native-lex /fresh/output
set -eu
test "$#" = 2
bin=$1
out=$2
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$out"
sha256sum "$bin" >"$out/translator.sha256"
status=0
nice -n 10 timeout 60s env XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$here" "$bin" package "$here/constant-tag-controls.xsh" "$out" >"$out/package.stdout" 2>"$out/package.stderr" || status=$?
printf '%s\n' "$status" >"$out/package.status"
test "$status" = 0
sha256sum -c "$out/translator.sha256"
for name in prepared_alpha prepared_beta prepared_wire prepared_compare prepared_choice prepared_match prepared_after_increment prepared_default; do
  test "$(grep -Ec '    Native \{ index: [0-9]+, name: "'"$name"'"' "$out/compiled.rs")" = 1
done
for refused in 'prepared_list: constant Tag' 'prepared_record: constant Record' 'prepared_payload: constant Tag' 'dynamic_payload: ExprTag'; do
  name=${refused%%:*}
  ! grep -E '    Native \{ index: [0-9]+, name: "'"$name"'"' "$out/compiled.rs" >/dev/null
  grep -Fx "interpreted: $refused" "$out/package.stdout"
done
sha256sum "$out/image" "$out/sources" "$out/compiled.rs"
