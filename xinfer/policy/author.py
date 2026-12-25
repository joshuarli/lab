"""Ask GPT-6.2 Sol for one xinfer policy module, judge each answer offline, and stop at a limit in dollars.

The author gets text and returns text. The design is in lab/evidence/refresh/2026-12-25-xinfer-policy.md.
"""

from argparse import ArgumentParser
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "lab")]
import check
import fleet_reader
import fleet_tickets as fleet

SYSTEM = "You write one module in XSH, a typed scripting language. Reply with the whole module in one ```xsh block and nothing else."
SOURCES = {
    "admission": ("omlx/scheduler.py", [(12189, 12261), (13059, 13079), (13081, 13089), (13575, 13691), (13701, 13703), (14166, 14265)]),
    "blocks": ("omlx/cache/paged_cache.py", [(1, 100000)]),
}
TASK = """Write the module `{unit}.xsh`.

The contract below is binding. Implement only the section `{unit}`, with exactly the exported types and functions it names.
Every function is pure. Prefer small, clear functions and precise types. Add a `##!` line for the module and a `##` line for each export, and
no other comments.

# Contract

{contract}

# Language guide

{guide}

# Library reference

{api}

# Donor source

{source}
"""
REFERENCE = ("method:List", "method:Map", "method:Bytes", "method:Digest", "api:bytes.concat", "api:bytes.from_text")
RETRY = """The judge refused this module:

{problem}

Reply with the whole corrected module."""


def text(*command: str) -> str:
    return subprocess.check_output(command, text=True)


def main() -> None:
    parser = ArgumentParser(description=__doc__, epilog=(
        "Example: author.py admission --out .work/tmp/author --tools DIR --xsht XSHT --dollars 5. "
        "Each round is one paid call. A rerun starts at round 1 and pays again. "
        "Ctrl-C stops the run and keeps the finished calls (SIGINT, shell 130). A second interrupt may force exit."))
    parser.add_argument("unit", choices=check.UNITS, help="module to ask for")
    parser.add_argument("--out", type=Path, required=True, help="keeps every call; one directory for all units, so that the limit covers them together")
    parser.add_argument("--tools", type=Path, required=True, help=check.TOOLS_HELP)
    parser.add_argument("--xsht", required=True, help="host xsht of the same XSH release, for the guide")
    parser.add_argument("--donor", type=Path, default=Path.home() / "repos/laputa-systems/omlx", help="oMLX clone that holds the pin")
    parser.add_argument("--dollars", type=float, required=True, help="most that all calls in --out may cost together at list prices")
    parser.add_argument("--rounds", type=int, default=6, help="most calls for this module (default: 6)")
    options = parser.parse_args()
    path, spans = SOURCES[options.unit]
    lines = text("git", "-C", str(options.donor), "show", f"{check.DONOR}:{path}").splitlines()
    prompt = TASK.format(
        unit=options.unit, contract=(HERE / "CONTRACT.md").read_text(), guide=text(options.xsht, "guide"),
        api="".join(text(options.xsht, "api", "--details", "full", query) for query in REFERENCE),
        source="\n\n".join("\n".join(lines[start - 1:end]) for start, end in spans))
    author = fleet.Sol(options.out, SYSTEM)
    carried = 0.0
    for number in range(1, options.rounds + 1):
        used = fleet_reader.spent(options.out / "calls")
        if used + fleet_reader.reserve(prompt) + carried > options.dollars:
            raise SystemExit(f"stopped before round {number}: ${used:.2f} of ${options.dollars:.2f} used")
        answer, read, written = author.ask(f"{options.unit}-{number}", prompt, session=options.unit)
        carried = (read + written) * fleet_reader.DOLLARS_PER_MILLION[fleet.SOL]["written"] / 1e6
        found = re.search(r"^```(?:xsh)?\n(.*?)^```", answer, re.S | re.M)
        problem = "the reply holds no complete code block"
        if found:
            module = found.group(1)
            (options.out / f"{options.unit}-{number}.xsh").write_text(module)
            problem = check.judge(options.unit, module.encode(), check.PUBLIC, options.tools, options.donor)
        used = fleet_reader.spent(options.out / "calls")
        print(f"{options.unit} round {number}: {read} tokens in, {written} out, ${used:.2f} used in all: {(problem or 'the public traces agree')[:200]!r}", file=sys.stderr)
        if problem is None:
            print(f"next: check.py {options.unit} --module {options.out / f'{options.unit}-{number}.xsh'} --tools {options.tools} --fresh 40")
            return
        prompt = RETRY.format(problem=problem[:6000])
    raise SystemExit(f"{options.unit}: the public traces still differ after {options.rounds} rounds")


if __name__ == "__main__":
    check.interruptible(main)
