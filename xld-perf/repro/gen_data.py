#!/usr/bin/env python3
"""Generates the deterministic synthetic tables the reduced kernels run on.

Usage: python3 gen_data.py OUTDIR

Shapes follow the measured aarch64 xld runtime-fixture closure:
  78,053 symbols with a ~3.2 MB string table,
  311,448 relocations in 15,361 sections,
  241,766 relocations in 5,716 loaded sections totalling ~6.8 MB of section bytes.
All files are little-endian and depend only on this script.
"""
import os
import struct
import sys

SYMBOLS = 78053
RELOC_GROUPS = 15361
RELOCATIONS = 311448
EMIT_GROUPS = 5716
EMIT_RELOCATIONS = 241766
EMIT_SECTION_BYTES = 6827608


def build_names(rng_like):
    names = []
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789_"
    for i in range(SYMBOLS):
        base = "_RNvNtCs" + f"{i:05d}_"
        length = 8 + (i * 7) % 40
        fill = "".join(alphabet[(i * 13 + j * 7) % len(alphabet)] for j in range(length))
        suffix = "@@VER1" if i % 97 == 0 else ""
        names.append(base + fill + suffix)
    return names


def split_counts(total, groups, salt):
    base = total // groups
    extra = total - base * groups
    return [base + (1 if (i * salt) % groups < extra else 0) for i in range(groups)]


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: gen_data.py OUTDIR", file=sys.stderr)
        return 2
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)

    names = build_names(None)
    strtab = bytearray()
    name_offsets = []
    for name in names:
        name_offsets.append(len(strtab))
        strtab += name.encode("ascii") + b"\0"
    with open(os.path.join(out, "strtab.bin"), "wb") as f:
        f.write(strtab)

    with open(os.path.join(out, "symtab.bin"), "wb") as f:
        for i, name_off in enumerate(name_offsets):
            info = ((1 if i % 5 == 0 else 0) << 4) | (i % 4)
            other = (i % 4)
            shndx = 1 + (i % 40)
            value = (i * 8) & 0xFFFFFFFFFFFF
            size = (i % 16) * 4
            f.write(struct.pack("<IBBHQQ", name_off, info, other, shndx, value, size))

    # Parse-shape relocations: 311,448 over 15,361 groups.
    group_counts = split_counts(RELOCATIONS, RELOC_GROUPS, 17)
    with open(os.path.join(out, "relocs.bin"), "wb") as f:
        f.write(struct.pack("<II", RELOC_GROUPS, 0))
        for g, count in enumerate(group_counts):
            section_len = 64 + (g * 37) % 4096
            f.write(struct.pack("<II", section_len, count))
            for k in range(count):
                offset = (k * 16) % max(4, section_len - 8)
                kind = 275 if k % 3 else 312
                symbol = (g * 13 + k * 7) % SYMBOLS
                addend = (g + k) * 3
                f.write(struct.pack("<QIIQ", offset, kind, symbol, addend & 0xFFFFFFFF))

    # Emit-shape groups: 5,716 sections, 241,766 relocations, 6,827,608 section bytes.
    emit_counts = split_counts(EMIT_RELOCATIONS, EMIT_GROUPS, 29)
    emit_lens = [0] * EMIT_GROUPS
    base_len = EMIT_SECTION_BYTES // EMIT_GROUPS
    extra_len = EMIT_SECTION_BYTES - base_len * EMIT_GROUPS
    for g in range(EMIT_GROUPS):
        emit_lens[g] = base_len + (1 if (g * 31) % EMIT_GROUPS < extra_len else 0)
    with open(os.path.join(out, "emit_sections.bin"), "wb") as f:
        remaining = EMIT_SECTION_BYTES
        block = bytes((i * 31 + 7) & 0xFF for i in range(4096))
        while remaining > 0:
            take = min(remaining, len(block))
            f.write(block[:take])
            remaining -= take
    with open(os.path.join(out, "emit_relocs.bin"), "wb") as f:
        f.write(struct.pack("<II", EMIT_GROUPS, 0))
        for g in range(EMIT_GROUPS):
            length = emit_lens[g]
            count = emit_counts[g]
            if count > 0 and count * 8 > length - 8:
                count = max(1, (length - 8) // 8)
                emit_counts[g] = count
            f.write(struct.pack("<II", length, count))
            offset = 0
            for k in range(count):
                offset = 8 + k * max(8, (length - 16) // max(1, count))
                if offset + 8 > length:
                    offset = length - 8
                kind = 257 if k % 2 else 275
                symbol = (g * 11 + k * 5) % SYMBOLS
                addend = (g * 3 + k) & 0xFFFFFFFF
                f.write(struct.pack("<QIIQ", offset, kind, symbol, addend))
    total_emit = sum(emit_counts)
    print(f"symbols={SYMBOLS} strtab_bytes={len(strtab)} relocations={sum(group_counts)} groups={RELOC_GROUPS} emit_groups={EMIT_GROUPS} emit_relocations={total_emit} emit_bytes={EMIT_SECTION_BYTES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
