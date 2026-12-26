#!/usr/bin/env python3
"""Fetch and verify the pinned Glimmer metadata files (no weights) into a directory."""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
PIN = ROOT / "xinfer/fixtures/glimmer-pin.json"
METADATA = [
    "chat_template.jinja", "config.json", "generation_config.json",
    "model.safetensors.index.json", "processor_config.json", "tokenizer.json",
    "tokenizer_config.json",
]


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: glimmer_metadata_fetch.py DIRECTORY")
        print("Fetches only the pinned config/tokenizer/template metadata files; no weights.")
        return 2
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    pin = json.loads(PIN.read_text())
    entries = {e["path"]: e for e in pin["files"]}
    base = f"https://huggingface.co/{pin['repo']}/resolve/{pin['revision']}"
    for name in METADATA:
        entry = entries[name]
        path = target / name
        if not path.is_file() or path.stat().st_size != entry["size"] or hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            with urllib.request.urlopen(f"{base}/{name}", timeout=120) as response:
                data = response.read()
            path.write_bytes(data)
        if path.stat().st_size != entry["size"] or hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            print(f"metadata mismatch: {name}")
            return 1
        print(f"ok {name} {entry['size']}")
    print(f"pinned metadata verified: {len(METADATA)} files revision {pin['revision']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
