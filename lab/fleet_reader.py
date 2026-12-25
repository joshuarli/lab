"""Give the reading prompts that a fleet run saved to GPT-6.2 Sol, and stop before a limit in dollars.

The reader gets text and returns text. Nothing runs. The design is in lab/evidence/refresh/2026-12-25-fleet-sol-reader.md.
"""

from argparse import ArgumentParser
import fcntl
import json
import math
from pathlib import Path

import fleet_agent as agent
import fleet_tickets as fleet

DOLLARS_PER_MILLION = {
    fleet.SOL: dict(fresh=2.0, cached=0.1, written=2.5, output=10.0),
    fleet.LUNA: dict(fresh=0.1, cached=0.01, written=0.125, output=0.5),
}


def cost(usage: dict, model: str = fleet.SOL) -> float:
    cached, written = (usage["input_tokens_details"][name] for name in ("cached_tokens", "cache_write_tokens"))
    amounts = dict(fresh=usage["input_tokens"] - cached - written, cached=cached, written=written, output=usage["output_tokens"])
    return sum(amounts[name] * price for name, price in DOLLARS_PER_MILLION[model].items()) / 1e6


def reserve(prompt: str) -> float:
    """More than one call with this prompt can cost: a token has at least one byte."""
    size, price = len(prompt.encode()) + len(agent.READER.encode()), DOLLARS_PER_MILLION[fleet.SOL]
    return (size * price["written"] + fleet.LONGEST_ANSWER * price["output"]) / 1e6


def answered(call: Path) -> str | None:
    try:
        return fleet.answer_from(json.loads((call / "response.json").read_text()), fleet.SOL).text
    except (OSError, ValueError, fleet.LostCall):
        return None


def spent(calls: Path) -> float:
    """What all calls cost. One without a readable answer counts as the most it can have cost."""
    total = 0.0
    for call in calls.iterdir():
        try:
            total += cost(json.loads((call / "response.json").read_text())["usage"])
        except (OSError, ValueError, KeyError, TypeError):
            prompt = call / "prompt.md"
            total += reserve(prompt.read_text() if prompt.exists() else "")
    return total


def replay(prompts: dict[str, str], reader: fleet.Calls, dollars: float) -> None:
    for name, prompt in prompts.items():
        call = reader.out / "calls" / name
        if answered(call) is not None:
            if (call / "prompt.md").read_text() != prompt:
                raise SystemExit(f"{call} answers another prompt: use a new output directory")
            continue
        before = spent(reader.out / "calls")
        if before + reserve(prompt) > dollars:
            raise SystemExit(f"at most ${before:.2f} is spent: the next call could pass the limit")
        try:
            reply, _, _ = reader.ask(name, prompt)
        except fleet.LostCall as error:
            raise SystemExit(f"{name}: {error}. Run the same command again to go on") from None
        print(name, "reports" if agent.found(reply) else "no defects", f"${before:.2f} before", flush=True)


def amount(text: str) -> float:
    value = float(text)
    if not (math.isfinite(value) and value > 0):
        raise ValueError
    return value


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="output directory of a finished run of fleet_agent.py")
    parser.add_argument("out", type=Path, help="private output directory; the same command goes on after an interruption")
    parser.add_argument("--samples", type=int, default=2)
    parser.add_argument("--dollars", type=amount, required=True,
                        help="start no call that could pass this limit at list prices; it covers this output directory")
    options = parser.parse_args()
    out = options.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with (out / "lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(f"another replay uses {out}") from None
        saved = {}
        for row in map(json.loads, (options.run / "results.jsonl").read_text().splitlines()):
            if row["readings"]:
                again = options.run / "calls" / f"{row['ticket']}-again-reader-1" / "prompt.md"
                saved[row["ticket"]] = (again if again.exists() else options.run / "calls" / f"{row['ticket']}-reader-1" / "prompt.md").read_text()
        prompts = {f"{ticket}-{sample}": prompt for sample in range(1, options.samples + 1) for ticket, prompt in saved.items()}
        replay(prompts, fleet.Sol(out, agent.READER, agent.CALL_LIMIT), options.dollars)


if __name__ == "__main__":
    main()
