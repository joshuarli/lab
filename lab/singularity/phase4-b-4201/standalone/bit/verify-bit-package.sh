#!/usr/bin/env bash
# Verify the compact bit-only package artifact and keep valid-but-unsupported controls refused.
set -euo pipefail
test "$#" = 3
translator=$(realpath "$1")
package=$(realpath "$2")
phase="$3"
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
case "$phase" in baseline|candidate) ;; *) exit 2 ;; esac
test -x "$translator"
test -f "$package/compiled.rs" && test -f "$package/coverage.stdout"
actual=$(LC_ALL=C awk '/^    Native \{ index: [0-9]+, name: "/ { split($0,a,"name: \""); name=a[2]; sub(/\".*/,"",name); print name }' "$package/compiled.rs" | LC_ALL=C sort)
all='align_up
argument_first_before_shift
conflict_message
fn_bit_and
fn_bit_or
fn_clear_bits
fn_word_and
fn_word_or
fn_word_sar
fn_word_shl
fn_word_shr
fn_word_xor
guarded
negated
receiver_first'
if [ "$phase" = baseline ]; then
    test "$actual" = negated
    grep -Fxq 'compiled: 1 of 15 functions' "$package/coverage.stdout"
    for pair in align_up:word_and conflict_message:bit_and fn_bit_and:bit_and fn_bit_or:bit_or fn_clear_bits:clear_bits fn_word_and:word_and fn_word_or:word_or fn_word_xor:word_xor fn_word_shl:word_shl fn_word_shr:word_shr fn_word_sar:word_sar guarded:word_shl receiver_first:word_shl argument_first_before_shift:word_shl; do
        grep -Fxq "interpreted: ${pair%%:*}: method ${pair##*:} with 1 arguments on Int" "$package/coverage.stdout"
    done
else
    test "$actual" = "$all"
    grep -Fxq 'compiled: 15 of 15 functions' "$package/coverage.stdout"
    ! grep -q '^interpreted:' "$package/coverage.stdout"
    for method in bit_and bit_or clear_bits word_and word_or word_xor word_shl word_shr word_sar; do
        grep -Fq "rt.int_bit_method(\"$method\"," "$package/compiled.rs"
    done
fi
# These actual source controls pass the pinned product checker. Exact rejection
# remains part of the declared boundary rather than silent type erasure.
cd "$here"
for name in unsigned_receiver unsigned_operand bounded_receiver unrelated_float; do
    status=0
    "$translator" translate bit-refusal-controls.xsh "$name" > "$package/$name.stdout" 2> "$package/$name.stderr" || status=$?
    test "$status" = 1 && test ! -s "$package/$name.stdout"
    cmp "bit-refusal-$name.stderr" "$package/$name.stderr"
done
sha256sum "$translator" "$package/image" "$package/sources" "$package/compiled.rs"
printf '%s exact bit-only admission and refusal controls passed\n' "$phase"
