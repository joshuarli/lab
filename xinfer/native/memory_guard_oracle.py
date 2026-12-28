#!/usr/bin/env python3
"""Oracle for the host-memory admission guard checks (offline, CPU only).

usage: memory_guard_oracle.py check ACTUAL_JSONL

The synthetic fake server uses two slots, chunk 4 and a 16-token prompt so lane
"a" stays active through tick 4. Readings (floor 1000, resume 1250, sample
every 2 ticks): 500, 0, 1000, 0, 1250, 2000. Sampling ticks are 1, 3 and 5.
"""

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
    problems: list[str] = []

    def expect(cond: bool, message: str) -> None:
        if not cond:
            problems.append(message)

    expect(records.get("policy.start_neg") == "guard-args", f"start_neg {records.get('policy.start_neg')!r}")
    expect(records.get("policy.start_zero") == "guard-args", f"start_zero {records.get('policy.start_zero')!r}")
    expect(records.get("policy.observe_neg") == "guard-available", f"observe_neg {records.get('policy.observe_neg')!r}")
    expect(records.get("policy.observe_900") == {"limited": True, "samples": 1, "ticks": 1, "limited_ticks": 1},
           f"observe_900 {records.get('policy.observe_900')!r}")
    expect(records.get("policy.observe_1100") == {"limited": True, "samples": 2, "ticks": 2, "limited_ticks": 2},
           f"observe_1100 {records.get('policy.observe_1100')!r}")
    expect(records.get("policy.observe_1250") == {"limited": False, "samples": 3, "ticks": 3, "limited_ticks": 2},
           f"observe_1250 {records.get('policy.observe_1250')!r}")
    expect(records.get("policy.observe_999") == {"limited": True, "samples": 4, "ticks": 4, "limited_ticks": 3},
           f"observe_999 {records.get('policy.observe_999')!r}")
    expect(records.get("policy.due_0") is True, f"due_0 {records.get('policy.due_0')!r}")
    expect(records.get("policy.advance") == {"due": False, "ticks": 1, "samples": 0},
           f"advance {records.get('policy.advance')!r}")

    expected_ticks = {
        1: {"limited": True, "samples": 1, "limited_ticks": 1, "last_available": 500, "waiting": ["b"]},
        2: {"limited": True, "samples": 1, "limited_ticks": 2, "last_available": 500, "waiting": ["b"]},
        3: {"limited": True, "samples": 2, "limited_ticks": 3, "last_available": 1000, "waiting": ["b"]},
        4: {"limited": True, "samples": 2, "limited_ticks": 4, "last_available": 1000, "waiting": ["b"]},
        5: {"limited": False, "samples": 3, "limited_ticks": 4, "last_available": 1250, "waiting": []},
        6: {"limited": False, "samples": 3, "limited_ticks": 4, "last_available": 1250, "waiting": []},
    }
    for tick in range(1, 7):
        row = records.get(f"tick.{tick}")
        if row is None:
            problems.append(f"missing tick.{tick}")
            continue
        exp = expected_ticks[tick]
        for key, value in exp.items():
            expect(row.get(key) == value, f"tick.{tick}.{key} {row.get(key)!r} != {value!r}")
        active = row["prefilling"] + row["running"]
        if tick <= 4:
            expect("a" in active, f"tick.{tick}: lane a not active {active!r}")
            expect("b" not in active, f"tick.{tick}: lane b admitted while limited {active!r}")
        else:
            expect("b" in active, f"tick.{tick}: lane b not admitted after resume {active!r}")
    for p in problems:
        print("FAIL", p)
    policy = len([name for name in records if name.startswith("policy.")])
    print(f"memory-guard: {len(problems)} failures; ticks=6 policy={policy}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
