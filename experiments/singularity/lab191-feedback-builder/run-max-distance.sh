#!/bin/sh
set -eu
test "$#" = 3 || { echo 'usage: sh run-max-distance.sh EXACT_XLD_SOURCE EXACT_XSH_BIN_DIRECTORY NEW_OUTPUT_DIRECTORY' >&2; exit 2; }
script=$(cd "$(dirname "$0")" && pwd)
source=$(cd "$1" && pwd)
runtime=$(cd "$2" && pwd)
out=$3
test ! -e "$out" && test ! -L "$out"
mkdir "$out"
cd "$out"
ulimit -v 1048576
printf '%s  %s\n' e17a08e99089e26265b62786b0e231a4e3dc6299fa4d9bc43861d135514386f2 "$runtime/xsh" f7e5e2d7546ccc355ecd0fe98b3bb37aa6e36b61a66b2667df9bf527b0e9f82a "$runtime/xsht" | sha256sum -c -
mkdir -p src/codec src/contracts tests/codec
for path in src/codec/inflate.xsh src/codec/adler32.xsh src/contracts/failure.xsh tests/codec/inflate_test.xsh xsht-config.ini; do cp "$source/$path" "$path"; done
test "$(git hash-object src/codec/inflate.xsh)" = 70369c3df4d9dcba7713fb5b2a472627fb132900
test "$(git hash-object src/codec/adler32.xsh)" = 3a996a1509a7c045bb652e1915aad7351ef06466
test "$(git hash-object src/contracts/failure.xsh)" = b9ad8b8cfb21999c0f6e85a79499e172e3ac2ac9
test "$(git hash-object tests/codec/inflate_test.xsh)" = a0bd42889be637908369b64f3e76146f54a52f5c
test "$(git hash-object xsht-config.ini)" = 7c942deb08a4385fea4861dabb78acb69b861005
patch -o src/codec/candidate.xsh src/codec/inflate.xsh < "$script/bounded-accumulator.patch"
printf '%s  %s\n' 6260229db91eeb5d33f44912004f1108aaa9097a7ac47fdb4569162b6265c569 src/codec/candidate.xsh | sha256sum -c -
python3 "$script/max-distance.py"
python3 "$script/max-distance-oracle.py"
sha256sum max-distance-manifest.json max-distance-baseline.xsh max-distance-treatment.xsh
export PATH="$runtime:$PATH" XSH_PREPARED_CACHE=off
nice -n 10 timeout 90s "$runtime/xsht" check max-distance-baseline.xsh max-distance-treatment.xsh
guard() { test "$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)" -ge 1572864; }
for mode in default forced; do
  if [ "$mode" = forced ]; then export XSH_INTERNAL_TEST_FORCE_FRAMES=1; else unset XSH_INTERNAL_TEST_FORCE_FRAMES; fi
  for arm in baseline treatment; do
    guard
    nice -n 10 timeout 90s "$runtime/xsh" "max-distance-$arm.xsh" > "max-distance-$arm-$mode.out" 2> "max-distance-$arm-$mode.err"
  done
done
python3 "$script/verify-max-distance.py"
