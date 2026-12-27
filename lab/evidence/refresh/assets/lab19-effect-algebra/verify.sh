#!/bin/sh
# Reproduce LAB19 with a pinned released xsh and an independently pinned XTS tree.
# Inputs are read-only; OUTPUT must not already exist.
set -eu
test "$#" = 3
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
xsh=$(realpath "$1")
xts=$(realpath "$2")
work=$(realpath -m "$3")
test ! -e "$work"
test "$(sha256sum "$xsh" | cut -d' ' -f1)" = 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
(cd "$xts"; sha256sum -c "$here/xts-inputs.sha256")
mkdir -p "$work/baseline" "$work/candidate" "$work/receipts"
for arm in baseline candidate; do
  for item in src dev tests xsht-config.ini tools.toml; do cp -a "$xts/$item" "$work/$arm/"; done
done
(cd "$work/candidate"; patch --batch --fuzz=0 -p1 < "$here/scanner.patch")
cp "$here/effect-model.xsh" "$here/effect-controls.xsh" "$work"
for route in normal forced; do
  unset XSH_INTERNAL_TEST_FORCE_FRAMES
  if [ "$route" = forced ]; then export XSH_INTERNAL_TEST_FORCE_FRAMES=1; fi
  for arm in baseline candidate; do
    (cd "$work/$arm"; timeout 60 "$xsh" dev/scanner-oracle.xsh) > "$work/receipts/oracle-$route-$arm.stdout" 2> "$work/receipts/oracle-$route-$arm.stderr"
    test ! -s "$work/receipts/oracle-$route-$arm.stderr"
    test "$(sha256sum "$work/receipts/oracle-$route-$arm.stdout" | cut -d' ' -f1)" = 5b7dcc2b6d9608ca7b1ffc638982a63a2703bd6d8e1447042b28c772f7929930
  done
  (cd "$work"; timeout 30 "$xsh" effect-model.xsh) > "$work/receipts/model-$route.stdout" 2> "$work/receipts/model-$route.stderr"
  cmp "$work/receipts/model-$route.stdout" "$here/receipts/model-$route.stdout"
  test ! -s "$work/receipts/model-$route.stderr"
  for mode in success partial-hoist original-first-fault invalid-first-fault repeat-fault reuse-fault repeat-overflow reuse-overflow; do
    selector=$mode; a=12; b=0; want=3
    case "$mode" in
      success) b=4; want=0;;
      repeat-overflow) selector=repeat-fault; a=-9223372036854775808; b=-1;;
      reuse-overflow) selector=reuse-fault; a=-9223372036854775808; b=-1;;
    esac
    set +e
    (cd "$work"; timeout 30 "$xsh" effect-controls.xsh -- "$selector" "$a" "$b") > "$work/receipts/control-$route-$mode.stdout" 2> "$work/receipts/control-$route-$mode.stderr"
    status=$?
    set -e
    test "$status" = "$want"
    cmp "$work/receipts/control-$route-$mode.stdout" "$here/receipts/control-$route-$mode.stdout"
    sed 's|^executable: .*|executable: <PINNED-XSH>|' "$work/receipts/control-$route-$mode.stderr" > "$work/receipts/control-$route-$mode.normalized"
    cmp "$work/receipts/control-$route-$mode.normalized" "$here/receipts/control-$route-$mode.stderr"
  done
done
(cd "$work/receipts"; sha256sum -c "$here/receipts/oracle-digests.txt")
echo 'LAB19: four XTS transcripts, two finite-model routes, sixteen actual control invocations match frozen outputs'
