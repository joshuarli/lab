#!/bin/sh
# Args: pinned input archive, pinned XLD tree, shipping xsh/xsht bin dir,
# existing pinned rustc executable, new output dir. Actual parser + codec only.
set -eu
test "$#" = 5
archive=$(realpath "$1"); root=$(realpath "$2"); bin=$(realpath "$3"); rust=$(realpath "$4"); out=$(realpath -m "$5")
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
test "$(sha256sum "$archive" | cut -d' ' -f1)" = a0e0870039c61cde91053276a3debf48380d7e8c3c075984f07236cb812e85de
test "$(sha256sum "$bin/xsh" | cut -d' ' -f1)" = 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
test "$(sha256sum "$bin/xsht" | cut -d' ' -f1)" = 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9
test "$(git hash-object "$root/src/contracts/object.xsh")" = 8a6f271fe32a0b973697c8187a930de6b3abf17b
"$rust" --version --verbose | grep -Fx 'commit-hash: 5b7b37aefcb5b2fba3c2392bc9065b9e4602d494'
mkdir -p "$out/objects" "$out/results"
ar t "$archive" >"$out/archive.members"
cmp "$here/archive.members" "$out/archive.members"
set --
while IFS= read -r name; do
 ar p "$archive" "$name" >"$out/objects/$name"
 printf '%s\t%s\t%s\n' "$name" "$(stat -c %s "$out/objects/$name")" "$(sha256sum "$out/objects/$name"|cut -d' ' -f1)"
 set -- "$@" "$out/objects/$name"
done <"$here/object.members" >"$out/object.manifest.tsv"
cmp "$here/object.manifest.tsv" "$out/object.manifest.tsv"
env XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$root" "$bin/xsht" check "$here/atoms.xsh"
for mode in default forced; do
 if [ "$mode" = forced ]; then
   setenv() { env XSH_INTERNAL_TEST_FORCE_FRAMES=1 "$@"; }
 else
   setenv() { env -u XSH_INTERNAL_TEST_FORCE_FRAMES "$@"; }
 fi
 status=0
 setenv XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$root" nice -n 10 timeout 120s "$bin/xsh" "$here/atoms.xsh" -- "$@" >"$out/results/atoms.$mode.tsv" 2>"$out/results/atoms.$mode.stderr" || status=$?
 printf '%s\n' "$status" >"$out/results/atoms.$mode.status"
 test "$status" = 0; test ! -s "$out/results/atoms.$mode.stderr"
 status=0
 setenv XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$root" nice -n 10 timeout 30s "$bin/xsh" "$here/atoms.xsh" -- --source-control >"$out/results/source.$mode.tsv" 2>"$out/results/source.$mode.stderr" || status=$?
 printf '%s\n' "$status" >"$out/results/source.$mode.status"
 test "$status" = 0; test ! -s "$out/results/source.$mode.stderr"
done
cmp "$out/results/atoms.default.tsv" "$out/results/atoms.forced.tsv"
cmp "$out/results/source.default.tsv" "$out/results/source.forced.tsv"
cmp "$here/results/atoms.default.tsv" "$out/results/atoms.default.tsv"
cmp "$here/results/source.default.tsv" "$out/results/source.default.tsv"
"$rust" --edition=2024 -D warnings -C opt-level=3 "$here/packed-codec.rs" -o "$out/packed-codec"
nice -n 10 "$out/packed-codec" "$out/results/atoms.default.tsv" "$out/results/source.default.tsv" >"$out/results/codec.stdout"
cmp "$here/results/codec.stdout" "$out/results/codec.stdout"
