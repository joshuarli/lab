"""Score the second author comparison and the negation study from the harness's trial records.

usage: python3 -B lab/analysis/second_model.py RUN... ; RUN is NAME=DIR of a guide-trials output.
Designs: lab/evidence/refresh/2026-12-25-second-model.md and 2026-12-25-negation.md.
"""

from collections import defaultdict
import json
from pathlib import Path
import random
from statistics import median
import sys

PRICES = {  # dollars per million tokens: fresh, cached and written input, output
    "gpt-6-luna": (0.1, 0.01, 0.125, 0.5),
    "gpt-6.2-sol": (2.0, 0.1, 2.5, 10.0),
}
DRAWS = 20_000


def dollars(model: str, usage: dict) -> float:
    counts = [usage[name] or 0 for name in ("input", "cache_read", "cache_write", "output")]
    return sum(count * price for count, price in zip(counts, PRICES[model], strict=True)) / 1e6


def load(folder: Path) -> list[dict]:
    rows = []
    for file in sorted(folder.glob("*/trials/*/*/trial.json")):
        record = json.loads(file.read_text())
        attempts = record["attempts"]
        statuses = [attempt["status"] for attempt in attempts]
        model = record["model"].split("/")[1]
        first = file.parent / "attempt-0" / "submitted-check.json"
        check = json.loads(first.read_text()) if first.exists() else ((attempts[0]["evaluation"] or {}).get("check") if attempts else None)
        rows.append(dict(
            arm=file.relative_to(folder).parts[0], task=record["task"], sample=record["sample"], state=record["state"], statuses=statuses,
            first=statuses[:1] == ["correct"], final="correct" in statuses, programs=len(attempts),
            repaired=first.exists(), negated="err[parse.not-prefix]" in json.dumps(check),
            checked=bool(attempts) and bool(attempts[0]["evaluation"]) and attempts[0]["evaluation"]["check"]["exit"] == 0,
            tokens=sum(attempt["reply"]["usage"]["total"] or 0 for attempt in attempts),
            dollars=sum(dollars(model, attempt["reply"]["usage"]) for attempt in attempts),
            seconds=(record["finished"] or 0) - record["started"], folder=str(file.parent)))
    return rows


def compare(left: list[dict], right: list[dict], key: str) -> str:
    """Matched difference right minus left in points, with a bootstrap over tasks."""
    cells = {(row["task"], row["sample"]): row for row in left if row["state"] == "done"}
    pairs = defaultdict(list)
    for row in right:
        other = cells.get((row["task"], row["sample"]))
        if other and row["state"] == "done":
            pairs[row["task"]].append(int(row[key]) - int(other[key]))
    tasks, chance = list(pairs.values()), random.Random(20261225)
    flat = [value for task in tasks for value in task]
    if not flat:
        return f"{key}: no matched pairs"
    draws = []
    for _ in range(DRAWS):
        drawn = [value for task in chance.choices(tasks, k=len(tasks)) for value in task]
        draws.append(sum(drawn) / len(drawn))
    draws.sort()
    low, high = draws[int(DRAWS * 0.025)], draws[int(DRAWS * 0.975)]
    return (f"{key}: {100 * sum(flat) / len(flat):+.1f} points [{100 * low:+.1f}, {100 * high:+.1f}], "
            f"{flat.count(1)} better, {flat.count(-1)} worse, {len(flat)} pairs")


def main() -> None:
    runs = {}
    for argument in sys.argv[1:]:
        name, folder = argument.split("=", 1)
        for row in load(Path(folder)):
            runs.setdefault(f"{name}/{row['arm']}", []).append(row)
    for name, rows in runs.items():
        done = [row for row in rows if row["state"] == "done"]
        solved = [row for row in done if row["final"]]
        ok = max(len(solved), 1)
        print(f"{name}: {len(done)} done of {len(rows)}; first {sum(r['first'] for r in done)}, within three {len(solved)}, "
              f"first passes checker {sum(r['checked'] for r in done)}, first changed by repair {sum(r['repaired'] for r in done)}, first with prefix not {sum(r['negated'] for r in done)}, "
              f"programs {sum(r['programs'] for r in done)}, tokens per accepted {sum(r['tokens'] for r in done) // ok}, "
              f"dollars {sum(r['dollars'] for r in rows):.2f}, median seconds {median([r['seconds'] for r in solved] or [0]):.0f}")
    for left, right in (("luna/old", "luna/xsh"), ("luna/ts", "luna/xsh"), ("sol/ts", "sol/xsh"), ("luna/xsh", "sol/xsh"),
                        ("luna/guide", "luna/negation"), ("sol/guide", "sol/negation")):
        if left in runs and right in runs:
            for key in ("first", "final"):
                print(f"{right} minus {left}, {compare(runs[left], runs[right], key)}")
    tasks = sorted({row["task"] for rows in runs.values() for row in rows})
    print("task", *runs, sep=" | ")
    for task in tasks:
        cells = [[row for row in rows if row["task"] == task] for rows in runs.values()]
        print(task, *(f"{sum(r['first'] for r in cell)}/{sum(r['final'] for r in cell)}" for cell in cells), sep=" | ")


if __name__ == "__main__":
    main()
