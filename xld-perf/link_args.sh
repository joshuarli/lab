#!/bin/sh
# Prints the runtime-fixture link argument list, one argument per line, for a manifest and sysroot.
# Usage: sh link_args.sh MANIFEST OBJECTS_DIR SYSROOT ARCH OUTPUT
# ARCH is aarch64 or x86_64; the ELF machine and sysroot paths follow it.
set -eu
manifest=$1
objects=$2
sysroot=$3
arch=$4
output=$5
case "$arch" in
    aarch64) machine=aarch64linux ;;
    x86_64) machine=elf_x86_64 ;;
    *) echo "link_args: unknown arch: $arch" >&2; exit 2 ;;
esac
printf '%s\n' \
    -m "$machine" \
    -static \
    -e _start \
    --gc-sections \
    -z norelro \
    --defsym=__isoc23_sscanf=sscanf \
    --defsym=__isoc23_strtol=strtol \
    "$sysroot/usr/lib/crt1.o" \
    "$sysroot/usr/lib/crti.o"
awk -F '\t' -v dir="$objects" '$1 == "obj" { print dir "/" $2 }' "$manifest"
printf '%s\n' \
    --start-group \
    "$sysroot/usr/lib/libc.a" \
    "$sysroot/gcc/libgcc.a" \
    --end-group \
    "$sysroot/usr/lib/crtn.o" \
    -o "$output"
