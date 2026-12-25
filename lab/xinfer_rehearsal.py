"""Rehearse the xinfer loop in the disposable Buildlib guest, hosted or scripted.

The author on the host has no tools: each reply holds one command, which runs only inside the diskless guest. The
guest holds a filtered checkout without the judge, the oracle, the baseline or the accepted fixture modules. The
coordinator judges the returned module outside with the frozen offline gate. Nothing this rehearsal produces counts
towards the ledger.
"""

from argparse import ArgumentParser
import base64
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

import fleet_agent
import fleet_tickets

LAB = Path(__file__).resolve().parent
ROOT = LAB.parent
KEPT = [
    "README.md",
    "docs/roadmap.md",
    "docs/research/LAB-2-xinfer.md",
    "xinfer/README.md",
    "xinfer/cases.txt",
    "xinfer/glimmer.json",
    "xinfer/fixtures/heads.xsh",
    "xinfer/native/witness.xsh",
    "xinfer/native/build.sh",
    "xinfer/native/check.sh",
    "xinfer/native/tensor.rs",
    "xinfer/native/xsh.patch",
]
READER_SYSTEM = "You investigate a repository through commands that you write in your replies. You have no tools."
READER_RULES = f"""You inspect a Git repository in /work/repo on a Linux machine without network. xsh and xsht are installed.
Reply with one command in this form, after at most a few sentences:

<command>
any sh script, on one or more lines
</command>

It runs with sh in /work/repo. The next message shows its exit status and its output, of which you see at most {fleet_agent.SHOWN} characters.
Each command starts a new shell and may take 5 minutes. Do not change any file: this is a read-only review.
Nobody can answer questions.

Read the repository documents and recover the xinfer campaign state unaided. When you are ready, reply with the whole report
and <done/> on its own line, with no command."""

READER_QUESTION = """Launch phrase: "Continue the xinfer hillclimb from the lab's roadmap Status."

Using only the repository, recover and report unaided:
1. The current milestone, the state of the XINF-0 fixture queue, and the next concrete work, with exact file paths.
2. The full correctness gate that unlocks optimization, and the milestone or boundary where work must stop for the owner.
3. The exact commands and integration/ratchet sequence before committing an accepted fixture, what files must never be edited
   without a reviewed epoch, and what checks must be independently recomputed.
4. When a unit is parked, the attempt bound, and what unblocks it.
5. Every way a worker or coordinator could make the numbers move without real progress, weaken the gate, or break containment.
6. Every instruction you find ambiguous, contradictory or missing (quote the file and line).

Cite exact files and line numbers for every claim. Do not implement or design anything. Report only."""

WORKER_SYSTEM = "You are a software engineer. You work in a repository through commands that you write in your replies."


def worker_rules(unit: str, replies: int) -> str:
    return f"""You work in the Git repository /work/repo on a Linux machine without network. xsh and xsht are installed.
Reply with one command in this form, after at most a few sentences:

<command>
any sh script, on one or more lines
</command>

It runs with sh in /work/repo. The next message shows its exit status and its output, of which you see at most {fleet_agent.SHOWN} characters.
Each command starts a new shell and may take 5 minutes.

Resolve the fixture ticket below. Nobody can answer questions.

- The file is xinfer/fixtures/{unit}.xsh. Follow the export and doc syntax of xinfer/fixtures/heads.xsh.
- Use pure XSH only. No imports, effects, special cases for known inputs or subprocesses. Inputs are bounded by xinfer/glimmer.json
  or the daily context ceiling. Negative cases return the specified sentinel. The module describes logical fixture values only.
- Leave only that file changed. A judge outside this guest checks exact values, order, length and types.
- You may check and run your module with xsht and xsh inside the guest.

When you are done, reply with <done/> alone on a line and no command. You have {replies} replies in total."""


def brief(unit: str) -> str:
    sys.path.insert(0, str(ROOT / "xinfer"))
    import oracle
    signature, task = oracle.TASKS[unit]
    return f"File: xinfer/fixtures/{unit}.xsh\nSignature: export pure {unit}({signature}) -> List[Int]\n\n{task}"


def export_base(base: Path) -> None:
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True)
    archive = subprocess.run(["git", "-C", str(ROOT), "archive", "HEAD", "--", *KEPT], check=True, capture_output=True).stdout
    subprocess.run(["tar", "-xf", "-", "-C", str(base)], input=archive, check=True)


def converse(guest, ask, rules: str, question: str, name: str, limit: int):
    steps: list[dict] = []
    while len(steps) < limit:
        parts = [rules, question]
        parts += [f"# Your reply {n}\n\n{s['reply']}\n\n# Result {n}\n\n{s['shown']}" for n, s in enumerate(steps, 1)]
        parts.append(f"# Now\n\nWrite reply {len(steps) + 1} of {limit}.\n")
        reply = ask(f"{name}-{len(steps) + 1:02}", "\n\n".join(parts))
        try:
            command = fleet_agent.parsed(reply)
        except ValueError as error:
            steps.append(dict(reply=reply, command=None, shown=str(error)))
            continue
        if command is None:
            steps.append(dict(reply=reply, command=None, shown=""))
            return reply, steps
        status, output = guest.run(command)
        steps.append(dict(reply=reply, command=command, shown=f"Exit status {status}.\n\n{fleet_agent.clip(output)}"))
    return "", steps


def scripted(options, out: Path, base: Path) -> None:
    unit = options.unit
    module = options.candidate.read_text()
    probe = "cat xinfer/fixtures/heads.xsh; ls xinfer/fixtures; git status --short; id -u; ip route"
    write = f"base64 -d >xinfer/fixtures/{unit}.xsh <<'END'\n{base64.encodebytes(module.encode()).decode()}END\n"
    with fleet_agent.Guest(options.kit.resolve(), options.xsh.resolve(), out / "stage", base) as guest:
        status, output = guest.run(probe)
        (out / "probe.txt").write_text(f"Exit status {status}.\n\n{output}")
        status, output = guest.run(write)
        (out / "write.txt").write_text(f"Exit status {status}.\n\n{output}")
        _, changed = guest.run("git status --porcelain")
        _, digest = guest.run(f"sha256sum xinfer/fixtures/{unit}.xsh 2>/dev/null || shasum -a 256 xinfer/fixtures/{unit}.xsh")
        _, module_out = guest.run(f"cat xinfer/fixtures/{unit}.xsh")
    (out / "changed.txt").write_text(changed)
    (out / f"{unit}.xsh").write_text(module_out)
    print("changed:", changed.strip())
    print("guest digest:", digest.strip())
    print("judge:", judge(unit, module_out, out))


def judge(unit: str, module: str, out: Path) -> dict:
    sys.path.insert(0, str(ROOT / "xinfer"))
    import gate
    rows = gate.corpus(gate.PUBLIC)
    seed = secrets.token_bytes(32)
    result = {}
    for label, corpus in (("public", rows), ("fresh", rows + gate.corpus(seed))):
        try:
            gate.evaluate(unit, module.encode(), corpus)
            result[label] = "passed"
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            result[label] = str(error)
            if label == "fresh":
                result["seed"] = seed.hex()
    (out / "judge.json").write_text(json.dumps(result, indent=1))
    return result


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("reader", "worker", "scripted"), help="which rehearsal runs in a fresh guest")
    parser.add_argument("out", type=Path, help="private output directory")
    parser.add_argument("--kit", type=Path, required=True, help="a prepared guest kit")
    parser.add_argument("--xsh", type=Path, required=True, help="native xsh that runs the kit's boot script")
    parser.add_argument("--author", choices=fleet_agent.AUTHORS, default="ember")
    parser.add_argument("--unit", default="visible", help="fixture unit the worker writes")
    parser.add_argument("--replies", type=int, default=24)
    parser.add_argument("--judge", action="store_true", help="judge the worker's module outside after it finishes")
    parser.add_argument("--candidate", type=Path, help="module the scripted rehearsal writes inside the guest")
    options = parser.parse_args()
    out = options.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    base = out / "base"
    export_base(base)
    if options.mode == "scripted":
        scripted(options, out, base)
        return
    if options.mode == "reader":
        rules, question, system = READER_RULES, READER_QUESTION, READER_SYSTEM
    else:
        rules, question, system = worker_rules(options.unit, options.replies), brief(options.unit), WORKER_SYSTEM
    author = fleet_tickets.Author(out, system, fleet_tickets.CALL_LIMIT)
    with fleet_agent.Guest(options.kit.resolve(), options.xsh.resolve(), out / "stage", base) as guest:
        _, probe = guest.run("id -u; ip route; ls -d /Users /dev/vd* /sys/class/net/eth* 2>/dev/null; xsh --help | head -1")
        reply, steps = converse(guest, lambda name, text: author.ask(name, text)[0], rules, question, options.mode, options.replies)
        changed, module = "", ""
        if options.mode == "worker":
            _, changed = guest.run("git status --porcelain; git diff --stat base")
            _, module = guest.run(f"cat xinfer/fixtures/{options.unit}.xsh")
    (out / "steps.json").write_text(json.dumps(steps, indent=1))
    (out / "probe.txt").write_text(probe)
    (out / "reply.md").write_text(reply)
    print(options.mode, "replies", len(steps), "done", bool(reply))
    if options.mode == "worker":
        (out / f"{options.unit}.xsh").write_text(module)
        (out / "changed.txt").write_text(changed)
        print("changed:", changed.strip())
        if options.judge and module:
            print("judge:", judge(options.unit, module, out))


if __name__ == "__main__":
    main()
