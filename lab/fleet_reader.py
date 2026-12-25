"""Give the reading prompts that a fleet run saved to GPT-6.2 Sol, and stop before a limit in dollars.

The reader gets text and returns text. Nothing runs. The design is in lab/evidence/refresh/2026-12-25-fleet-sol-reader.md.
"""

from argparse import ArgumentParser
import json
from pathlib import Path

import fleet_agent as agent
import fleet_tickets as fleet

DOLLARS_PER_MILLION = dict(fresh=2.0, cached=0.1, written=2.5, output=10.0)
LARGEST_ANSWER = 0.5


def cost(usage: dict) -> float:
    cached, written = (usage["input_tokens_details"][name] for name in ("cached_tokens", "cache_write_tokens"))
    amounts = dict(fresh=usage["input_tokens"] - cached - written, cached=cached, written=written, output=usage["output_tokens"])
    return sum(amounts[name] * price for name, price in DOLLARS_PER_MILLION.items()) / 1e6


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="output directory of a finished run of fleet_agent.py")
    parser.add_argument("out", type=Path, help="private output directory; an interrupted replay resumes in it")
    parser.add_argument("--samples", type=int, default=2)
    parser.add_argument("--dollars", type=float, required=True, help="start no call that could pass this limit")
    options = parser.parse_args()
    reader = fleet.Sol(options.out.resolve(), agent.READER, agent.CALL_LIMIT)
    prompts = {}
    for row in map(json.loads, (options.run / "results.jsonl").read_text().splitlines()):
        if row["readings"]:
            again = options.run / "calls" / f"{row['ticket']}-again-reader-1" / "prompt.md"
            prompts[row["ticket"]] = (again if again.exists() else options.run / "calls" / f"{row['ticket']}-reader-1" / "prompt.md").read_text()
    for sample in range(1, options.samples + 1):
        for ticket, prompt in prompts.items():
            name = f"{ticket}-{sample}"
            answers = options.out.glob("calls/*/response.json")
            spent = sum(cost(json.loads(path.read_text())["usage"]) for path in answers)
            if (options.out / "calls" / name / "response.json").exists():
                continue
            if spent + LARGEST_ANSWER > options.dollars:
                raise SystemExit(f"${spent:.2f} is spent: the next call could pass the limit")
            reply, _, _ = reader.ask(name, prompt)
            print(name, "reports" if agent.found(reply) else "no defects", f"${spent:.2f} before", flush=True)


if __name__ == "__main__":
    main()
