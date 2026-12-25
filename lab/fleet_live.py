"""Let GPT-6 Luna write patches for open fleet tickets in a disposable guest, then ask GPT-6.2 Sol for remarks on each patch.

Nothing here decides whether a patch is good: a reviewer does, with the remarks beside the patch.
The design is in lab/evidence/refresh/2026-12-24-fleet-live.md.
"""

from argparse import ArgumentParser
from dataclasses import asdict, dataclass
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import uuid

import fleet_agent as agent
import fleet_reader
import fleet_tickets as fleet

LUNA_DOLLARS = 2.0
SOL_DOLLARS = 3.0
LONGEST_EXCHANGE = 1_000_000


@dataclass
class Trial:
    ticket: str
    outcome: str
    replies: int
    changed: list[str]
    dollars: float
    seconds: float
    lost: str | None


def most() -> float:
    """More than one call of Luna can cost."""
    price = fleet_reader.DOLLARS_PER_MILLION[fleet.LUNA]
    return (LONGEST_EXCHANGE * price["written"] + fleet.LONGEST_ANSWER * price["output"]) / 1e6


def spent(calls: Path) -> float:
    """What the calls of Luna cost. One without a readable answer counts as the most it can have cost."""
    total = 0.0
    for call in calls.iterdir():
        try:
            total += fleet_reader.cost(json.loads((call / "response.json").read_text())["usage"], fleet.LUNA)
        except (OSError, ValueError, KeyError, TypeError):
            total += most()
    return total


class Author(fleet.Luna):
    """Luna under a limit in dollars."""

    def ask(self, name: str, text: str, session: str | None = None) -> tuple[str, int, int]:
        if spent(self.out / "calls") + most() > LUNA_DOLLARS:
            raise fleet.BudgetSpent
        return super().ask(name, text, session)


def checked(folder: Path, digests: dict[str, str]) -> Path:
    for name, digest in digests.items():
        if fleet.sha256((folder / name).read_bytes()) != digest:
            raise SystemExit(f"{folder / name} differs from its pin")
    return folder


def guide(toolchain: Path, out: Path) -> str:
    path = out / f"guide-{toolchain.name}.md"
    if not path.exists():
        command = ["docker", "run", "--rm", "--network", "none", "-v", f"{toolchain}/xsht:/usr/local/bin/xsht:ro", fleet.IMAGE, "xsht", "guide"]
        path.write_bytes(subprocess.run(command, check=True, capture_output=True).stdout)
    return path.read_text()


def export(ticket: dict, tasks: dict, repositories: Path, modules: Path, out: Path) -> Path:
    """The whole repository at the ticket's base, with the pinned modules that its checkout holds but Git does not."""
    base = out / "bases" / ticket["name"]
    if base.exists():
        return base
    base = agent.export(repositories, ticket | dict(config=False), out)
    for name in tasks["modules"].get(ticket["repository"], {}):
        (base / name).parent.mkdir(exist_ok=True)
        shutil.copy(modules / name, base / name)
    if ticket["repository"] in tasks["core"]:
        (base / ".cache/xsh").mkdir(parents=True)
        archive = subprocess.run(["git", "-C", repositories / "xsh", "archive", ticket["xsh"], "core"], check=True, capture_output=True).stdout
        subprocess.run(["tar", "-xf", "-", "-C", base / ".cache/xsh"], input=archive, check=True)
    return base


def attempt(ticket: dict, text: str, author: fleet.Calls, kit: Path, xsh: Path, base: Path, written: str, turn: str) -> tuple[str, list[agent.Step], str]:
    stage, steps, session = author.out / "trials" / (ticket["name"] + turn), [], str(uuid.uuid4())
    try:
        with agent.Guest(kit, xsh, stage, base) as guest:
            outcome = agent.converse(guest, lambda question: author.ask(f"{ticket['name']}{turn}-{len(steps) + 1:02}", question, session)[0],
                                     written, text, steps, session=True)
            patch = agent.patch_of(guest)
    finally:
        if stage.exists():
            (stage / "steps.json").write_text(json.dumps([asdict(step) for step in steps], indent=1))
    return outcome, steps, patch or ""


def solve(ticket: dict, *arguments) -> tuple[Trial, str]:
    """One patch. A trial lost to the provider or the runner runs once more."""
    author, started, lost = arguments[1], time.monotonic(), None
    before = spent(author.out / "calls")
    for turn in ("", "-again"):
        try:
            outcome, steps, patch = attempt(ticket, *arguments, turn)
            break
        except fleet.LostCall as error:
            lost, outcome, steps, patch = f"{lost}; {error}" if lost else str(error), "lost", [], ""
    changed = re.findall(r"^diff --git a/(\S+)", patch, re.M)
    return Trial(ticket["name"], outcome, len(steps), changed, spent(author.out / "calls") - before, time.monotonic() - started, lost), patch


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "write", "remarks"), help="only export the repositories; ask Luna for patches; ask Sol for remarks")
    parser.add_argument("out", type=Path, help="private output directory; the same command goes on after an interruption")
    parser.add_argument("--toolchains", type=Path, required=True, help="holds one directory with Linux arm64 xsh and xsht for each XSH commit")
    parser.add_argument("--modules", type=Path, required=True, help="holds the pinned modules, such as vmlib/vm.xsh")
    parser.add_argument("--repositories", type=Path, required=True, help="directory with the stuff, buildlib, laputa and xsh checkouts")
    parser.add_argument("--kit", type=Path, required=True, help="a kit from bench/codemode/guest/prepare.xsh")
    parser.add_argument("--xsh", type=Path, required=True, help="a native xsh that runs the kit's boot script")
    options = parser.parse_args()
    os.umask(0o022)
    out = options.out.resolve()
    (out / "patches").mkdir(parents=True, exist_ok=True)
    tasks, texts = json.loads((fleet.LAB / "tasks/fleet-live.json").read_text()), fleet.texts("fleet-live-texts")
    with (out / "lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(f"another run uses {out}") from None
        toolchains = {name: checked(options.toolchains.resolve() / name, digests) for name, digests in tasks["toolchains"].items()}
        for pins in tasks["modules"].values():
            checked(options.modules, pins)
        guides = {name: guide(toolchain, out) for name, toolchain in toolchains.items()}
        bases = {ticket["name"]: export(ticket, tasks, options.repositories, options.modules, out) for ticket in tasks["tickets"]}
        for ticket in tasks["tickets"]:
            if note := tasks["notes"].get(ticket["repository"]):
                texts[ticket["name"]] += f"\n\n# This checkout\n\n{note}"
        for name, toolchain in toolchains.items():
            agent.prepare(out / f"kit-{name}", options.kit.resolve(), toolchain)
        if options.mode == "prepare":
            return
        if options.mode == "remarks":
            patches = {ticket["name"]: out / "patches" / f"{ticket['name']}.diff" for ticket in tasks["tickets"]}
            prompts = {ticket["name"]: agent.reading(guides[ticket["xsh"]], texts[ticket["name"]], patches[ticket["name"]].read_text(), bases[ticket["name"]], [])
                       for ticket in tasks["tickets"] if patches[ticket["name"]].exists()}
            fleet_reader.replay(prompts, fleet.Sol(out / "sol", agent.READER, agent.CALL_LIMIT), SOL_DOLLARS)
            return
        results = out / "results.jsonl"
        done = {json.loads(line)["ticket"] for line in results.read_text().splitlines()} if results.exists() else set()
        author = Author(out, agent.SYSTEM, agent.CALL_LIMIT)
        for ticket in tasks["tickets"]:
            name = ticket["name"]
            if name in done:
                continue
            try:
                trial, patch = solve(ticket, texts[name], author, out / f"kit-{ticket['xsh']}", options.xsh.resolve(), bases[name], guides[ticket["xsh"]])
            except fleet.BudgetSpent:
                raise SystemExit("the next call could pass the limit") from None
            if patch:
                (out / "patches" / f"{name}.diff").write_text(patch)
            with results.open("a") as stream:
                stream.write(json.dumps(asdict(trial)) + "\n")
            print(name, trial.outcome, trial.replies, "replies", f"${trial.dollars:.3f}", f"{trial.seconds:.0f}s", trial.lost or "", flush=True)


if __name__ == "__main__":
    main()
