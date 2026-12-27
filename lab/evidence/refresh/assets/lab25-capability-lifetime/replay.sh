#!/bin/sh
# Exact released interpreter and linter; only a NEW disposable private output dir.
# Every write/move/removal happens within fresh per-case cwd/scratch.
set -eu
test "$#" = 3
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
xsh=$(realpath "$1"); xsht=$(realpath "$2"); work=$(realpath -m "$3")
test ! -e "$work"
test "$(sha256sum "$xsh" | cut -d' ' -f1)" = 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
test "$(sha256sum "$xsht" | cut -d' ' -f1)" = 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9
mkdir -p "$work/lint" "$work/lint-fixed" "$work/receipts"
cp "$here/capability-controls.xsh" "$here/write-error-controls.xsh" "$work"
cp "$here/lint/"*.xsh "$work/lint/"
normalize() {
  sed -E \
    -e 's@^executable: .*@executable: <PINNED-XSH>@' \
    -e 's@/[^[:space:]]*/(capability-controls|write-error-controls|temporary-defer|temporary-bare|temporary-block|plain-safe|negative|direct-release)\.xsh@<FIXTURE>/\1.xsh@g' \
    -e 's@^xsht (lint|check): (.*) in .*@xsht \1: \2 <TIMING-OMITTED>@' "$1"
}
capture() {
  name=$1; expected=$2; shift 2
  status=0
  "$@" > "$work/receipts/$name.stdout" 2> "$work/receipts/$name.stderr" || status=$?
  test "$status" = "$expected"
  for stream in stdout stderr; do
    normalize "$work/receipts/$name.$stream" > "$work/receipts/$name.$stream.normalized"
    cmp "$work/receipts/$name.$stream.normalized" "$here/receipts/$name.$stream"
  done
}
cd "$work"
for variant in temporary-defer temporary-bare temporary-block plain-safe negative; do
  expected=0
  case "$variant" in temporary-defer|temporary-bare|plain-safe) expected=1;; esac
  capture "lint-$variant" "$expected" timeout 10 "$xsht" lint --only lint.redundant-close "lint/$variant.xsh"
  cp "lint/$variant.xsh" "lint-fixed/$variant.xsh"
  capture "fix-$variant" 0 timeout 10 "$xsht" lint --only lint.redundant-close --fix "lint-fixed/$variant.xsh"
  cmp "lint-fixed/$variant.xsh" "$here/lint-fixed/$variant.xsh"
  capture "check-fixed-$variant" 0 timeout 10 "$xsht" check "lint-fixed/$variant.xsh"
done
capture check-direct-release 2 timeout 10 "$xsht" check lint/direct-release.xsh
set_route() {
  unset XSH_INTERNAL_TEST_FORCE_FRAMES
  if [ "$1" = forced ]; then export XSH_INTERNAL_TEST_FORCE_FRAMES=1; fi
}
# Execute in freshly created per-case cwd; source file is outside it, the
# fixture exclusively writes ./scratch within it.
tab=$(printf '\t')
tail -n +2 "$here/receipts/main-status.tsv" | while IFS="$tab" read -r route mode ident body expected; do
  set_route "$route"
  name="main-$route-$mode-$ident-$body"
  mkdir "$name"
  (cd "$name"; capture "$name" "$expected" timeout 10 "$xsh" ../capability-controls.xsh -- "$mode" "$ident" "$body")
done
while read -r route arm variant expected; do
  set_route "$route"
  name="run-$route-$arm-$variant"
  mkdir "$name"
  (cd "$name"; capture "$name" "$expected" timeout 10 "$xsh" "../$arm/$variant.xsh")
done < "$here/receipts/lint-exec-status.txt"
while read -r route mode expected; do
  set_route "$route"
  name="write-error-$route-$mode"
  mkdir "$name"
  (cd "$name"; capture "$name" "$expected" timeout 10 "$xsh" ../write-error-controls.xsh -- "$mode")
done < "$here/receipts/write-error-status.txt"
echo 'LAB25: 58 actual interpreter arms and exact lint/fix/check controls matched'
