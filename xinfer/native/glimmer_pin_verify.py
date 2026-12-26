#!/usr/bin/env python3
"""Verify restored pinned Glimmer checkpoint files against xinfer/fixtures/glimmer-pin.json."""

from __future__ import annotations

import fcntl
import hashlib
import json
import mmap
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
PIN = ROOT / "xinfer/fixtures/glimmer-pin.json"


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: glimmer_pin_verify.py MODEL_DIR")
        return 2
    directory = Path(sys.argv[1])
    pin = json.loads(PIN.read_text())
    expected = {entry["path"]: entry for entry in pin["files"]}
    missing = [name for name in expected if not (directory / name).is_file()]
    if missing:
        print(f"missing pinned files: {missing}")
        return 1
    total = 0
    block = mmap.mmap(-1, 1 << 22)  # page aligned, as uncached reads need
    for name, entry in sorted(expected.items()):
        path = directory / name
        size = path.stat().st_size
        if size != entry["size"]:
            print(f"size mismatch: {name} {size} != {entry['size']}")
            return 1
        digest = hashlib.sha256()
        with path.open("rb", buffering=0) as handle:
            # Keep 20 GB of checkpoint out of the file cache: the model is loaded right after this.
            fcntl.fcntl(handle, fcntl.F_NOCACHE, 1)
            while count := handle.readinto(block):
                digest.update(memoryview(block)[:count])
        if digest.hexdigest() != entry["sha256"]:
            print(f"sha256 mismatch: {name}")
            return 1
        total += size
    print(f"pin verified: {len(expected)} files {total} bytes revision {pin['revision']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
