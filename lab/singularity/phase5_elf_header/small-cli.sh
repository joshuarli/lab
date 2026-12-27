#!/bin/sh
# Reuse exact previous independently qualified tiny objects, never link64.
set -eu
[ "$#" = 3 ] || exit 2
work=$(realpath "$1"); bin=$(realpath "$2"); fixture=$(realpath "$3")
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$work/receipt/small-cli"
for arm in A B; do
  for mode in default forced; do
    (
      dir="$work/$arm"
      export HOME="$dir/home" TMPDIR="$dir/tmp" XDG_CACHE_HOME="$dir/cache" PATH="$bin:$PATH" XSH_MODULE_PATH="$dir"
      # The separate small prior oracle uses its standard local prepared cache.
      unset XSH_PREPARED_CACHE
      if [ "$mode" = forced ]; then export XSH_INTERNAL_TEST_FORCE_FRAMES=1; else unset XSH_INTERNAL_TEST_FORCE_FRAMES; fi
      out="$work/receipt/small-cli/$arm-$mode"
      mkdir "$out"
      cd "$out"
      cp "$fixture/main.o" "$fixture/answer.o" "$fixture/truncated.o" "$fixture/sample-rela.o" "$fixture/sample-crel.o" "$fixture"/bad-crel-*.o .
      sha256sum -c "$here/fixture-inputs.sha256"
      test ! -e bad
      run_case() {
        label=$1; expected=$2; shift 2; rc=0
        timeout 90 nice -n 10 "$bin/xsh" "$dir/src/main.xsh" -- "$@" >"$label.stdout" 2>"$label.stderr" || rc=$?
        printf '%s\n' "$rc" >"$label.rc"; test "$rc" = "$expected"
      }
      run_image() {
        obj=$1; label=$2; rc=0
        "./$obj" >"$label.stdout" 2>"$label.stderr" || rc=$?
        printf '%s\n' "$rc" >"$label.rc"; test "$rc" = 43
      }
      run_case positive 0 -m elf_x86_64 -static -e _start -o out main.o answer.o
      run_image out positive.run
      run_case emit 0 -m elf_x86_64 -static -e _start --emit-relocs -o emit.out main.o answer.o
      run_image emit.out emit.run
      run_case relocatable 0 -m elf_x86_64 -r -o both.o main.o answer.o
      run_case second_link 0 -m elf_x86_64 -static -e _start -o second.out both.o
      run_image second.out second.run
      run_case undef 1 -m elf_x86_64 -static -e _start -o bad main.o; test ! -e bad
      run_case truncated 1 -m elf_x86_64 -static -e _start -o bad truncated.o; test ! -e bad
      for style in rela crel; do run_case "$style" 0 -m elf_x86_64 -r -o "$style.out" "sample-$style.o"; done
      for i in 0 1 2 3 4; do run_case "bad-crel-$i" 1 -m elf_x86_64 -r -o bad "bad-crel-$i.o"; test ! -e bad; done
      sha256sum -c "$here/expected.sha256"
      printf '%s %s verified\n' "$arm" "$mode"
    )
  done
 done
for name in A-forced B-default B-forced; do diff -ru "$work/receipt/small-cli/A-default" "$work/receipt/small-cli/$name"; done
