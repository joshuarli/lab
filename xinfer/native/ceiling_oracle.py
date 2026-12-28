#!/usr/bin/env python3
"""Oracle for the context-ceiling checks (offline, synthetic mini-s config)."""

from __future__ import annotations

import json
import sys


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] != "check":
        print(__doc__)
        return 2
    records = {}
    for line in open(sys.argv[2]).read().splitlines():
        if not line.strip():
            continue
        name, _, raw = line.partition(" ")
        records[name] = json.loads(raw)
    expected = {
        "submit.small": "ok",
        "submit.over_ceiling": "context-length",
        "ceiling.max_position_embeddings": 4096,
        "generate.over_ceiling": "context-length",
        "http.status": "HTTP/1.1 400 Bad Request",
        "http.code": "context-length",
        "profile.model_max": 1048576,
        "profile.ctx_ceiling": 131072,
        "profile.reply_ceiling": 16384,
        "small.ctx_ceiling": 4096,
        "profile.prompt.boundary": 131072,
        "profile.prompt.over": 131073,
        "profile.submit.boundary": "ok",
        "profile.submit.over": "context-length",
        "profile.restore.boundary": "ok",
        "profile.restore.over": "context-length",
        "profile.reply.ok": "ok",
        "profile.reply.over": "request-max-tokens",
        "profile.decode.at_ceiling": True,
        "profile.decode.below_ceiling": False,
        "profile.decode.reply_limit": True,
    }
    problems = [f"{k}: {records.get(k)!r} != {v!r}" for k, v in expected.items() if records.get(k) != v]
    for p in problems:
        print("FAIL", p)
    print(f"ceiling: {len(problems)} failures; checks={len(expected)}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
