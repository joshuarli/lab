#!/bin/sh
# Linux host verification of exactly the published Crabc reference.
set -eu
test "$#" = 2
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
xsh=$(realpath "$1")
work=$(realpath -m "$2")
test ! -e "$work"
test "$(sha256sum "$xsh" | cut -d' ' -f1)" = 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
mkdir -p "$work"
cp "$here/nested-store-effects.xsh" "$work"
for route in normal forced; do
  unset XSH_INTERNAL_TEST_FORCE_FRAMES
  if [ "$route" = forced ]; then export XSH_INTERNAL_TEST_FORCE_FRAMES=1; fi
  for case in success add-overflow add-underflow rhs-first-fault uint-fault rhs rhs-fault selector-fault deadline; do
    selector=$case; a=5; b=4; divisor=2; expected=0
    case "$case" in
      add-overflow) selector=fault; a=9223372036854775807; b=1; divisor=1; expected=3;;
      add-underflow) selector=fault; a=-9223372036854775808; b=-1; divisor=1; expected=3;;
      rhs-first-fault) selector=fault; a=9223372036854775807; b=1; divisor=0; expected=3;;
      uint-fault) b=-2; expected=3;;
      rhs) b=20;;
      rhs-fault) b=9223372036854775807; expected=3;;
      selector-fault) b=9; divisor=0; expected=3;;
    esac
    p="$work/reference-$route-$case"
    set +e
    (cd "$work"; timeout 10 "$xsh" nested-store-effects.xsh -- "$selector" "$a" "$b" "$divisor") > "$p.stdout" 2> "$p.stderr"
    status=$?
    set -e
    test "$status" = "$expected"
    cmp "$p.stdout" "$here/receipts/reference-$route-$case.stdout"
    sed 's|^executable: .*|executable: <PINNED-XSH>|' "$p.stderr" > "$p.normalized"
    cmp "$p.normalized" "$here/receipts/reference-$route-$case.stderr"
  done
done
echo 'LAB23 reference: eighteen exact expected statuses, output and diagnostics matched'
