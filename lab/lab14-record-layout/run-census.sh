#!/bin/sh
# Reproduce bounded actual 64-object GNU parser cohort; no link/build.
# Args: exact archived rlib, pinned XLD source root, shipping 4201 bin dir,
# new output dir.
set -eu
test "$#" = 4
archive=$(realpath "$1"); root=$(realpath "$2"); bin=$(realpath "$3"); out=$(realpath -m "$4")
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
test "$(sha256sum "$archive" | cut -d' ' -f1)" = a0e0870039c61cde91053276a3debf48380d7e8c3c075984f07236cb812e85de
test "$(git hash-object "$root/src/contracts/object.xsh")" = 8a6f271fe32a0b973697c8187a930de6b3abf17b
test "$(sha256sum "$bin/xsh" | cut -d' ' -f1)" = 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
test "$(sha256sum "$bin/xsht" | cut -d' ' -f1)" = 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9
mkdir -p "$out/objects" "$out/results"
ar t "$archive" >"$out/archive.members"
grep -E '\.o$' "$out/archive.members" >"$out/object.members"
test "$(wc -l <"$out/object.members")" = 64
test "$(LC_ALL=C sort -u "$out/object.members" | wc -l)" = 64
test "$(grep -Ec '^[A-Za-z0-9_.-]+\.o$' "$out/object.members")" = 64
set --
while IFS= read -r name; do
 ar p "$archive" "$name" >"$out/objects/$name"
 test -s "$out/objects/$name"
 printf '%s\t%s\t%s\n' "$name" "$(stat -c %s "$out/objects/$name")" "$(sha256sum "$out/objects/$name" | cut -d' ' -f1)"
 set -- "$@" "$out/objects/$name"
done <"$out/object.members" >"$out/object.manifest.tsv"
cmp "$here/object.manifest.tsv" "$out/object.manifest.tsv"
nice -n 10 env XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$root" "$bin/xsht" check "$here/census.xsh"
for route in default forced; do
 status=0
 if [ "$route" = forced ]; then
  nice -n 10 timeout 120s env XSH_PREPARED_CACHE=off XSH_INTERNAL_TEST_FORCE_FRAMES=1 XSH_MODULE_PATH="$root" "$bin/xsh" "$here/census.xsh" -- "$@" >"$out/results/$route.stdout" 2>"$out/results/$route.stderr" || status=$?
 else
  nice -n 10 timeout 120s env -u XSH_INTERNAL_TEST_FORCE_FRAMES XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$root" "$bin/xsh" "$here/census.xsh" -- "$@" >"$out/results/$route.stdout" 2>"$out/results/$route.stderr" || status=$?
 fi
 printf '%s\n' "$status" >"$out/results/$route.status"
 test "$status" = 0
done
for stream in stdout stderr status; do cmp "$out/results/default.$stream" "$out/results/forced.$stream"; done
cmp "$here/results/default.stdout" "$out/results/default.stdout"
for run in a1 a2; do
 status=0
 nice -n 10 timeout 120s env -u XSH_INTERNAL_TEST_FORCE_FRAMES XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$root" "$bin/xsht" runtime-stats --json "$out/results/$run.stats.json" "$here/census.xsh" -- "$@" >"$out/results/$run.stdout" 2>"$out/results/$run.stderr" || status=$?
 printf '%s\n' "$status" >"$out/results/$run.status"
 test "$status" = 0
 cmp "$out/results/default.stdout" "$out/results/$run.stdout"
 cmp "$out/results/default.stderr" "$out/results/$run.stderr"
done
# Independent readelf count oracle on same exact inputs.
while IFS= read -r name; do
 sec=$(LC_ALL=C readelf -Wh "$out/objects/$name" | awk '$1=="Number" && $2=="of" && $3=="section" && $4=="headers:" {print $5}')
 sym=$(LC_ALL=C readelf -Ws "$out/objects/$name" | awk '/^Symbol table .* contains [0-9]+ entries:/ {for(i=1;i<=NF;i++) if($i=="contains") n+=$(i+1)} END{print n+0}')
 rel=$(LC_ALL=C readelf -Wr "$out/objects/$name" | awk '/^Relocation section .* contains [0-9]+ entr/ {for(i=1;i<=NF;i++) if($i=="contains") n+=$(i+1)} END{print n+0}')
 printf '%s\t%s\t%s\t%s\n' "$name" "$sec" "$sym" "$rel"
done <"$out/object.members" >"$out/results/readelf.tsv"
cmp "$here/results/readelf.tsv" "$out/results/readelf.tsv"
