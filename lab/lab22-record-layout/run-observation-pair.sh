#!/bin/sh
# Actual fixed XTS cohorts, only AFTER exact artifact/source prereg and successful
# qualify-trace-control.sh. No compilation or repo edits. No timing conclusion.
# Args baseline bin dir, observer bin dir, SHA256 manifest for all four exact
# executable files, XTS root, fresh results directory, qualified control dir.
set -eu
test "$#" = 6
a=$(realpath "$1"); b=$(realpath "$2"); manifest=$(realpath "$3"); xts=$(realpath "$4"); out=$(realpath -m "$5"); control=$(realpath "$6")
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
test -f "$control/COMPLETE"
test ! -e "$out"
test "$(git hash-object "$xts/src/scanner/scanner.xsh")" = 4f13c35eea59a91e4d2fea839e7b77a8444e1aa8
test "$(sha256sum "$xts/src/parser/parser.xsh" | cut -d' ' -f1)" = 35760066ff3a3d6cfb29f20b16782ca69d169e2ec312f2112a8387f661af9cad
test "$(sha256sum "$here/record-summary.awk" | cut -d' ' -f1)" = b9546f4ec41f5484b81b0aa07df025feafb45542c5df7a4423d3ab7eddcbe1d1
test "$(sha256sum "$here/shape-manifest.tsv" | cut -d' ' -f1)" = 32813d641aa8cb4479fcc34289416906d4b73d3d867640c6dce9a322d91178d7
# Manifest from prospective exact matched build: absolute paths, one per bin.
test "$(wc -l <"$manifest")" = 4
for p in "$a/xsh" "$a/xsht" "$b/xsh" "$b/xsht"; do
  test "$(awk -v p="$p" 'substr($0,65,2)=="  " && substr($0,67)==p {n++} END{print n+0}' "$manifest")" = 1
done
sha256sum -c "$manifest"
mkdir -p "$out"
cp "$manifest" "$out/artifact.sha256"

# Every arm gets private HOME/cache/tmp/output. Keep unmodified argv input sets;
# trace default/forced and baseline/observer off controls, stats separately.
run() {
  workload=$1; arm=$2; route=$3; executable=$4; flag=$5; kind=$6; shift 6
  d="$out/$workload-$arm-$route-$kind"
  mkdir -p "$d/home" "$d/cache" "$d/tmp"
  if [ "$kind" = stats ] || [ "$kind" = stats-trace ]; then
    set -- runtime-stats --json "$d/stats.json" "$xts/src/xts.xsh" -- transpile tests/external/tinyspy "$d/js" "$@"
  else
    set -- "$xts/src/xts.xsh" -- transpile tests/external/tinyspy "$d/js" "$@"
  fi
  if [ "$route" = forced ]; then set -- XSH_INTERNAL_TEST_FORCE_FRAMES=1 XSH_LAB22_RECORD_TRACE="$flag" "$executable" "$@"
  else set -- XSH_LAB22_RECORD_TRACE="$flag" "$executable" "$@"
  fi
  status=0
  (cd "$xts"; nice -n 10 timeout 180s env -u XSH_LAB14_PACKED_RECORDS -u XSH_LAB14_PACKED_TRACE -u XSH_INTERNAL_TEST_FORCE_FRAMES XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$xts" HOME="$d/home" XDG_CACHE_HOME="$d/cache" TMPDIR="$d/tmp" LC_ALL=C "$@") >"$d/stdout" 2>"$d/stderr" || status=$?
  printf '%s\n' "$status" >"$d/status"
  test "$status" = 0
  test -z "$(find "$d/js" ! -type f ! -type d -print)"
  (cd "$d/js"; find . -type f -print | LC_ALL=C sort) >"$d/js.paths"
  case "$workload" in
    source7) printf '%s\n' ./src/constants.js ./src/index.js ./src/internal.js ./src/restoreAll.js ./src/spy.js ./src/spyOn.js ./src/utils.js;;
    tests5) printf '%s\n' ./test/class.test.js ./test/index.test.js ./test/mod/mod.js ./test/mod/mod.test.js ./test/mod/other.js;;
    *) exit 2;;
  esac | LC_ALL=C sort >"$d/expected.paths"
  cmp "$d/expected.paths" "$d/js.paths"
  (cd "$d/js"; while IFS= read -r path; do sha256sum "$path"; done <"$d/js.paths") >"$d/js.sha256"
  if [ "$kind" = stats ] || [ "$kind" = stats-trace ]; then
    jq -e '.tracking_active == true and .status == 0 and .workers.stage_count == 0 and .workers.alloc_count == 0 and .workers.alloc_bytes == 0' "$d/stats.json" >/dev/null
  fi
  if [ "$flag" = 1 ]; then
    awk '!/^xsh-lab22\t/' "$d/stderr" >"$d/nonwitness.stderr"
    awk -f "$here/record-summary.awk" "$here/shape-manifest.tsv" "$d/stderr" >"$d/summary.tsv"
  else
    test "$(grep -c '^xsh-lab22' "$d/stderr" || true)" = 0
    cp "$d/stderr" "$d/nonwitness.stderr"
  fi
}
cohort() {
  w=$1; shift
  for route in normal forced; do
    run "$w" A "$route" "$a/xsh" 0 plain "$@"
    run "$w" O "$route" "$b/xsh" 0 plain "$@"
    run "$w" B "$route" "$b/xsht" 1 stats-trace "$@"
    for stream in status stdout nonwitness.stderr js.sha256; do
      cmp "$out/$w-A-$route-plain/$stream" "$out/$w-O-$route-plain/$stream"
      cmp "$out/$w-A-$route-plain/$stream" "$out/$w-B-$route-stats-trace/$stream"
    done
  done
  # Preregistered whole-execution stats denominator, flag off. No trace
  # allocation overhead mixed in, no timing claim. Distinct A/A runs.
  for n in 1 2; do
    run "$w" "A$n" normal "$a/xsht" 0 stats "$@"
    for stream in status stdout nonwitness.stderr js.sha256; do
      cmp "$out/$w-A-normal-plain/$stream" "$out/$w-A$n-normal-stats/$stream"
    done
    jq -e '.tracking_active == true and .status == 0 and .workers.stage_count == 0' "$out/$w-A$n-normal-stats/stats.json" >/dev/null
  done
  # B trace runs use xsht solely to capture worker stage/allocation witness.
  # Their tracking includes instrumentation and is NOT a performance result.
  # A1/A2 no-trace stats provide actual whole execution denominator.
  # No worker activity in these stats is necessary, not proof of arbitrary OS
  # thread isolation; review unexpected concurrency before clone attribution.
}
cohort source7 src/constants.ts src/index.ts src/internal.ts src/restoreAll.ts src/spy.ts src/spyOn.ts src/utils.ts
cohort tests5 test/class.test.ts test/index.test.ts test/mod/mod.test.ts test/mod/mod.ts test/mod/other.ts
printf 'actual fixed cohort output/trace and stats parity passed (review raw metrics and worker evidence)\n' >"$out/COMPLETE"
