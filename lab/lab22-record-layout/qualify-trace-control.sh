#!/bin/sh
# Future exact observation-control gate. Parent approval and prospective
# matched binary/source receipts REQUIRED before invocation.
# Args baseline xsh, expected SHA, observed xsh, expected SHA, XTS source root,
# fresh output dir. No compiler builds or consumer writes.
set -eu
test "$#" = 6
a=$(realpath "$1"); ah="$2"; b=$(realpath "$3"); bh="$4"; xts=$(realpath "$5"); out=$(realpath -m "$6")
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
verify() { test "$(sha256sum "$1" | cut -d' ' -f1)" = "$2"; }
verify "$a" "$ah"; verify "$b" "$bh"
test "$ah" != "$bh"
verify "$xts/src/scanner/scanner.xsh" fab47733a0945e05dc84c56c60c101be78666e47215a17830d6ae7792b2da2ca
verify "$xts/src/parser/parser.xsh" 35760066ff3a3d6cfb29f20b16782ca69d169e2ec312f2112a8387f661af9cad
verify "$here/trace-control.xsh" f6dde271b7b9bfa96b5cad6562ebc4c19888c27bfb47027c6f3d822449525596
verify "$here/xts-context-full.xsh" 82562b0cf53925b7811a3493f58e9fd069cd7da350d833381b1a9f2079c6f651
verify "$here/xts-ownership.xsh" c70157526f4c570141daaf4df69245eeda699f5aa7b46a0266700814ad65af19
verify "$here/record-summary.awk" b9546f4ec41f5484b81b0aa07df025feafb45542c5df7a4423d3ab7eddcbe1d1
verify "$here/shape-manifest.tsv" 32813d641aa8cb4479fcc34289416906d4b73d3d867640c6dce9a322d91178d7
test ! -e "$out"
mkdir -p "$out"
printf '%s\t%s\n%s\t%s\n' "$a" "$ah" "$b" "$bh" > "$out/binary-manifest.tsv"

run() {
  arm=$1; route=$2; stem=$3; xsh=$4; flag=$5
  d="$out/$stem-$arm-$route"
  mkdir -p "$d/home" "$d/cache" "$d/tmp"
  set -- env -u XSH_LAB14_PACKED_RECORDS -u XSH_LAB14_PACKED_TRACE -u XSH_LAB22_RECORD_TRACE -u XSH_INTERNAL_TEST_FORCE_FRAMES
  if [ "$route" = forced ]; then set -- "$@" XSH_INTERNAL_TEST_FORCE_FRAMES=1; fi
  if [ "$flag" != off ]; then set -- "$@" XSH_LAB22_RECORD_TRACE="$flag"; fi
  status=0
  nice -n 10 timeout 60s "$@" XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$xts" HOME="$d/home" XDG_CACHE_HOME="$d/cache" TMPDIR="$d/tmp" LC_ALL=C "$xsh" "$here/$stem.xsh" >"$d/stdout" 2>"$d/stderr" || status=$?
  printf '%s\n' "$status" >"$d/status"
  test "$status" = 0
  cmp "$here/controls-baseline/$stem-normal.stdout" "$d/stdout"
  if [ "$flag" = 1 ]; then
    awk '!/^xsh-lab22\t/' "$d/stderr" >"$d/nonwitness.stderr"
    cmp "$here/controls-baseline/$stem-normal.stderr" "$d/nonwitness.stderr"
    awk -f "$here/record-summary.awk" "$here/shape-manifest.tsv" "$d/stderr" > "$d/summary.tsv"
  else
    cmp "$here/controls-baseline/$stem-normal.stderr" "$d/stderr"
    test "$(grep -c '^xsh-lab22' "$d/stderr" || true)" = 0
  fi
}
for route in normal forced; do
 for stem in trace-control xts-context-full xts-ownership; do
  run A "$route" "$stem" "$a" off
  run O "$route" "$stem" "$b" off
  run B "$route" "$stem" "$b" 1
 done
 # Only actual emitted traces between markers; no fake trace values.
 d="$out/trace-control-B-$route"
 for section in POSITIVE NEGATIVE; do
  awk -v start="LAB22_${section}_BEGIN" -v finish="LAB22_${section}_END" '
  $0==start { if(active||begin++)exit 2; active=1;next }
  $0==finish {if(!active||end++)exit 2;active=0;next}
  active {if($1!="xsh-lab22")exit 3; print}
  END{if(active||begin!=1||end!=1)exit 4}
  ' "$d/stderr" >"$d/$section.trace"
  awk -f "$here/record-summary.awk" "$here/shape-manifest.tsv" "$d/$section.trace" >"$d/$section.summary.tsv"
 done
 # Positive known exact Cursor and Context must emit actual new construction
 # and recorded actual live-alias make_mut strong-clone event. If optimized
 # differently, retain the raw trace and hold; never manufacture a count.
 awk -F '\t' '
 $2=="new_constructs" && ($1=="cursor" || $1=="context"){c[$1]=$3}
 $2=="strong_clone_events" && ($1=="cursor" || $1=="context"){k[$1]=$3}
 $2=="ambiguous_events" && $3!=0{bad=1}
 END{exit !(c["cursor"]>0&&c["context"]>0&&k["cursor"]>0&&k["context"]>0&&!bad)}
 ' "$d/POSITIVE.summary.tsv"
 # Both genuine same-width impostor constructions must be seen and rejected
 # by classification; do not rely on unrelated other-width events.
 awk -F '\t' '
 $1=="xsh-lab22"&&$2=="construct-new"&&$4==11 {
   if($7~/"kind":Bool/)wrong_kind++
   if($7~/"token_start":Int/)wrong_name++
 }
 END{exit !(wrong_kind>0&&wrong_name>0)}
 ' "$d/NEGATIVE.trace"
 awk -F '\t' '
 $1=="cursor"&&($2=="new_constructs"||$2=="strong_clone_events"||$2=="same_unique_events"||$2=="spread_reads")&&$3!=0 {bad=1}
 $1=="other_width_match"&&$2=="construct-new"{other=$3}
 END{exit !(other>=2&&!bad)}
 ' "$d/NEGATIVE.summary.tsv"
done
run malformed normal trace-control "$b" 2
printf 'actual trace controls, default/forced and malformed-off passed\n' >"$out/COMPLETE"
