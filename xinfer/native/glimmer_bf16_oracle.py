#!/usr/bin/env python3
"""Oracle for the tiny BF16 Glimmer fixture (donor CPU logits)."""

import json
import sys


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    expected = json.loads(open(sys.argv[1]).read())
    actual = json.loads(open(sys.argv[2]).read())
    problems = []
    if actual.get("dtype") != "bf16":
        problems.append(f"dtype {actual.get('dtype')}")
    got = actual.get("logits", [])
    ref = expected["logits"]
    tol = expected["tolerance"]
    if len(got) != len(ref):
        problems.append(f"length {len(got)} != {len(ref)}")
    else:
        worst = max(abs(a - b) for a, b in zip(got, ref))
        if worst > tol:
            problems.append(f"max diff {worst} > {tol}")
        print(f"bf16 fixture: {len(ref)} logits max_diff={worst:.6g} tolerance={tol}")
    for p in problems:
        print("FAIL", p)
    print(f"glimmer-bf16: {len(problems)} failures")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
