#!/usr/bin/env bash
# Supplemental shared B native executable parity. Not a shipping-product gate.
set -euo pipefail
if [ "$#" -ne 6 ]; then
    printf 'usage: %s INTERPRETER NATIVE SCRIPT MODES COMPILED_RS OUTDIR\n' "$0" >&2
    exit 2
fi
interpreter=$(realpath "$1")
native=$(realpath "$2")
script=$(realpath "$3")
modes=$(realpath "$4")
compiled=$(realpath "$5")
out=$(realpath -m "$6")
mkdir -p "$out"
test -x "$interpreter" && test -x "$native" && test -f "$script" && test -f "$modes" && test -f "$compiled"
test ! -e "$out/results.tsv"
frozen="$(dirname "$script")/baseline-interpreter"
package="$(dirname "$compiled")"
for file in "$frozen/SHA256SUMS" "$frozen/results.tsv" "$(dirname "$script")/tag_alpha.xsh" "$(dirname "$script")/tag_beta.xsh" "$package/image" "$package/sources"; do test -f "$file"; done
sha256sum -c "$frozen/SHA256SUMS" > "$out/frozen-check.log"
sha256sum "$frozen/SHA256SUMS" "$interpreter" "$native" "$script" "$modes" "$compiled" "$package/image" "$package/sources" "$(dirname "$script")/tag_alpha.xsh" "$(dirname "$script")/tag_beta.xsh" "$frozen/results.tsv" > "$out/SHA256SUMS"
LC_ALL=C awk '
  /^    Native \{ index: [0-9]+, name: "/ {
    split($0, a, "name: \""); name=a[2]; sub(/\".*/, "", name);
    id=$0; sub(/^    Native \{ index: /, "", id); sub(/,.*/, "", id);
    if (seen_id[id]++ || seen_name[name]++ || name == "") exit 1;
    print id "\t" name
  }
' "$compiled" > "$out/native-table.tsv"
test -s "$out/native-table.tsv"
printf 'feature\tselector\tarm\tstatus\twitnesses\tstdout_parity\tstderr_parity\n' > "$out/results.tsv"

# Canonicalize only the program's own documented identity line, and remove well-formed
# opt-in native dispatch receipts. Every other byte is preserved (require LF-terminated
# textual stderr; the production native gate likewise requires UTF-8 diagnostics).
normalize() {
    local stderr=$1 exe=$2 observed=$3 normalized=$4 calls=$5
    if [ -s "$stderr" ]; then
        test "$(tail -c 1 "$stderr" | od -An -tu1 | tr -d '[:space:]')" = 10 ||
            { echo "unterminated stderr: $stderr" >&2; return 1; }
    fi
    # The witness is printed once per actual compiled function. Verify exact shape.
    LC_ALL=C awk -v expected="$exe" -v observed="$observed" -v calls="$calls" '
    BEGIN { FS="\t"; printf "" > calls }
    NR == FNR { table[$1]=$2; next }
    /^xsh-native-dispatch\t/ {
      if (observed != 1 || NF != 3 || $2 !~ /^[0-9]+$/ || !($2 in table) || table[$2] != $3 || seen[$3]++) {
        print "invalid native dispatch receipt: " $0 > "/dev/stderr"; exit 1
      }
      print $3 >> calls
      next
    }
    /^executable: / {
      if ($0 != "executable: " expected) {
        print "wrong diagnostic executable identity: " $0 > "/dev/stderr"; exit 1
      }
      print "executable: <invoked program>"; next
    }
    { print }
    ' "$out/native-table.tsv" "$stderr" > "$normalized"
}

verify_witnesses() {
    local calls=$1 required=$2 forbidden=$3
    local name
    if [ "$required" != '-' ]; then
        local -a names
        IFS=, read -r -a names <<< "$required"
        for name in "${names[@]}"; do
            grep -Fxq "$name" "$calls" || { echo "missing native witness $name in $calls" >&2; return 1; }
        done
    fi
    if [ "$forbidden" != '-' ]; then
        local -a names
        IFS=, read -r -a names <<< "$forbidden"
        for name in "${names[@]}"; do
            if grep -Fxq "$name" "$calls"; then echo "unexpected native witness $name in $calls" >&2; return 1; fi
        done
    fi
}

run_arm() {
    local feature=$1 selector=$2 expected=$3 required=$4 forbidden=$5 arm=$6
    local p="$out/$feature/$selector/$arm" status=0 exe observed forced=0
    local -a cmd envargs
    mkdir -p "$out/$feature/$selector"
    case "$arm" in
        interp-default) exe="$interpreter"; observed=0; cmd=("$exe" "$script" -- "$selector") ;;
        interp-forced) exe="$interpreter"; observed=0; forced=1; cmd=("$exe" "$script" -- "$selector") ;;
        native-normal) exe="$native"; observed=0; cmd=("$exe" "$selector") ;;
        native-observed) exe="$native"; observed=1; cmd=("$exe" "$selector") ;;
        native-forced) exe="$native"; observed=1; forced=1; cmd=("$exe" "$selector") ;;
        *) return 1 ;;
    esac
    envargs=(-u XSH_MODULE_PATH -u XSH_PREPARED_CACHE_RECEIPT -u XSH_COVERAGE_TRACE_DIR -u XSH_COVERAGE_COUNTED_V1_DIR -u XSH_INTERNAL_TEST_FORCE_FRAMES LC_ALL=C XSH_PREPARED_CACHE=off "XSH_NATIVE_TEST_DISPATCH=$observed")
    [ "$forced" = 0 ] || envargs+=(XSH_INTERNAL_TEST_FORCE_FRAMES=1)
    env "${envargs[@]}" timeout 45 nice -n 10 "${cmd[@]}" > "$p.stdout" 2> "$p.stderr" || status=$?
    printf '%s\n' "$status" > "$p.status"
    [ "$status" = "$expected" ] || { echo "$feature $selector $arm: expected status $expected, got $status" >&2; return 1; }
    normalize "$p.stderr" "$exe" "$observed" "$p.stderr.normalized" "$p.calls"
    if [[ "$arm" == interp-* ]]; then
        local prior="$frozen/$feature/$selector/${arm#interp-}"
        for ext in status stdout stderr; do cmp "$prior.$ext" "$p.$ext"; done
    fi
    if [ "$arm" = native-forced ]; then
        # This existing frame-force marker intentionally disables native_entry.
        test ! -s "$p.calls" || { echo "forced interpreter route unexpectedly dispatched" >&2; return 1; }
    elif [ "$observed" = 1 ]; then verify_witnesses "$p.calls" "$required" "$forbidden"; fi
    if [ "$arm" = interp-default ]; then
        printf '%s\t%s\t%s\t%s\t%s\tanchor\tanchor\n' "$feature" "$selector" "$arm" "$status" "$(wc -l < "$p.calls")" >> "$out/results.tsv"
    else
        local baseline="$out/$feature/$selector/interp-default"
        cmp "$baseline.stdout" "$p.stdout"
        cmp "$baseline.stderr.normalized" "$p.stderr.normalized"
        printf '%s\t%s\t%s\t%s\t%s\tequal\tequal\n' "$feature" "$selector" "$arm" "$status" "$(wc -l < "$p.calls")" >> "$out/results.tsv"
    fi
}

# Pipe-separated manifest, '-' for no names; no selector may reuse a path.
declare -A seen_modes
while IFS='|' read -r feature selector status required forbidden; do
    case "$feature" in ''|'#'*) continue ;; esac
    [[ "$feature" =~ ^[A-Za-z0-9_-]+$ && "$selector" =~ ^[A-Za-z0-9_:-]+$ && "$status" =~ ^[0-9]+$ ]] ||
        { echo "invalid mode: $feature $selector $status" >&2; exit 1; }
    [ -z "${seen_modes[$feature/$selector]+x}" ] || { echo "duplicate mode $feature/$selector" >&2; exit 1; }
    seen_modes[$feature/$selector]=1
    for arm in interp-default interp-forced native-normal native-observed native-forced; do
        run_arm "$feature" "$selector" "$status" "$required" "$forbidden" "$arm"
    done
done < "$modes"

sha256sum -c "$out/SHA256SUMS"
sha256sum -c "$frozen/SHA256SUMS" > "$out/frozen-check-final.log"
awk -F '\t' 'NR>1 { features[$1]++; if($3 ~ /^native-/) natives[$1]++} END { for(f in features) printf "%s: %d invocations, %d native arms\n", f,features[f],natives[f] }' "$out/results.tsv" | LC_ALL=C sort
