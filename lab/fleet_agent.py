"""Let Muse Ember repair 20 fleet repositories from inside a disposable guest and judge its patches offline.

The author on the host has no tools: each reply is text that holds one command. The command runs only in a guest without
network, disk or host directory. The design and the decision rule are in lab/evidence/refresh/2026-12-24-fleet-agent.md.
"""

from argparse import ArgumentParser
import base64
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tempfile
import time

import fleet_tickets as fleet
from fleet_tickets import LostCall, Verdict

KIT = {
    "vm.xsh": "3980d97d2f9a62d1b09ba0c9fa49ad821b28afc23270ec981168675568525962",
    "Image": "d2c654b11ff8be128a8007e6183663f482b42cff6b7f4a7eec09f677c8f4f60d",
    "root/bin/busybox": "5cedfa78664f5f3dc5e0bb41d95b48aeda0f4583b46447783e5361f5b091e0cc",
}
UNUSED = ("root/.rustup", "root/.cargo", "opt/llvm", "dev", "proc", "sys", ".dockerenv")
CALL_LIMIT = 500
REPLIES = 30
MEGABYTES = 3072
GUEST_SECONDS = 10_800
COMMAND_SECONDS = 420
SHOWN = 10_000
COMMAND = re.compile(r"<command>(.*?)</command>", re.S)
SYSTEM = "You are a software engineer. You work in a repository through commands that you write in your replies."
RULES = f"""You work in the Git repository /work/repo on a Linux machine without network. xsh, xsht, git and python3 are installed.
Reply with one command in this form, after at most a few sentences:

<command>
any sh script, on one or more lines
</command>

It runs with sh in /work/repo. The next message shows its exit status and its output, of which you see at most {SHOWN} characters.
Each command starts a new shell and may take 5 minutes.

Resolve the ticket below. Nobody can answer questions.

- Find the code that the ticket is about, and read the repository's own instructions where they help.
- Meet every statement of the ticket, and change nothing else.
- Add or change tests so that they fail without your change, and run the tests of what you changed.
- Before you finish, read your whole diff once more against each sentence of the ticket.

The files as you leave them are your patch. You do not need to commit. When you are done, reply with <done/> alone on a line and no command.
You have {REPLIES} replies in total. Work that is not finished by then counts as failed."""

JUDGE = r"""
{ cp -R /base /tmp/repo && cd /tmp/repo && git init -q . && git add -A -f && git -c user.name=a -c user.email=a@a commit -qm base; } || exit 1
git apply --whitespace=nowarn /work/patch.diff 2> /work/apply.log || { echo unapplied > /work/stage; exit 0; }
for test in $TESTS; do mkdir -p "$(dirname "$test")" && rm -rf "$test" && cp "/tree/$test" "$test" || exit 1; done
cd "$TEST_CWD" || exit 1
timeout 420 xsht test -j 2 --events-jsonl /work/events.jsonl "$@" > /work/test.log 2>&1
echo tested > /work/stage
"""


@dataclass
class Step:
    reply: str
    command: str | None
    shown: str


@dataclass
class Trial:
    ticket: str
    verdict: str | None = None
    outcome: str = ""
    replies: int = 0
    changed: list[str] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    author_seconds: float = 0
    seconds: float = 0
    lost: str | None = None


def prepare(kit: Path, source: Path, toolchain: Path) -> None:
    """A guest image with the judge's own userland, so that a test behaves in the guest as it does in the judge."""
    if kit.exists():
        return
    partial = kit.with_suffix(".partial")
    shutil.rmtree(partial, ignore_errors=True)
    (partial / "root/bin").mkdir(parents=True)
    (partial / "root/usr/local/bin").mkdir(parents=True)
    for name in ("dev", "proc", "sys"):
        (partial / "root" / name).mkdir()
    for name, digest in KIT.items():
        shutil.copy(source / name, partial / name)
        if fleet.sha256((partial / name).read_bytes()) != digest:
            raise SystemExit(f"{source / name} differs from its pin")
    for name in ("xsh", "xsht"):
        shutil.copy(toolchain / name, partial / "root/usr/local/bin" / name)
    shutil.copy(fleet.LAB / "guest/init", partial / "root/init")
    shutil.copy(fleet.LAB / "guest/hands", partial / "root/agent")
    shutil.copy(fleet.LAB / "guest/boot.xsh", partial / "boot.xsh")
    for file in (partial / "root").rglob("*"):
        file.chmod(0o755)
    name = subprocess.check_output(["docker", "create", "--network", "none", fleet.IMAGE], text=True).strip()
    try:
        unused = [part for path in UNUSED for part in ("--exclude", path)]
        with subprocess.Popen(["docker", "export", name], stdout=subprocess.PIPE) as exported:
            subprocess.run(["tar", "-cf", partial / "rootfs.tar", *unused, "@-"], stdin=exported.stdout, check=True)
        if exported.returncode:
            raise SystemExit("the judge image could not be exported")
    finally:
        subprocess.run(["docker", "rm", name], check=True, stdout=subprocess.DEVNULL)
    partial.rename(kit)


def export(repositories: Path, ticket: dict, out: Path) -> Path:
    """The whole repository before the fix, as a plain directory."""
    base = out / "bases" / ticket["name"]
    if not base.exists():
        partial = base.with_suffix(".partial")
        shutil.rmtree(partial, ignore_errors=True)
        partial.mkdir(parents=True)
        repository = repositories / ticket["repository"].split("/")[1]
        archive = subprocess.run(["git", "-C", repository, "archive", ticket["base"]], check=True, capture_output=True).stdout
        subprocess.run(["tar", "-xf", "-", "-C", partial], input=archive, check=True)
        if ticket["config"]:
            shutil.copy(out / "trees" / ticket["name"] / "xsht-config.ini", partial / "xsht-config.ini")
        partial.rename(base)
    return base


class Guest:
    """One diskless guest that holds one repository and runs commands in it."""

    def __init__(self, kit: Path, xsh: Path, stage: Path, base: Path):
        self.kit, self.xsh, self.stage, self.base = kit, xsh, stage, base

    def __enter__(self) -> "Guest":
        shutil.rmtree(self.stage, ignore_errors=True)
        (self.stage / "image/home/probe").mkdir(parents=True)
        shutil.copytree(self.base, self.stage / "image/work/repo", symlinks=True)
        (self.stage / "image/clock").write_text(str(int(time.time())))
        self.room, self.line, self.answers = tempfile.TemporaryDirectory(dir=Path.home() / ".s"), None, None
        address = str(Path(self.room.name) / "hands")
        with socket.socket(socket.AF_UNIX) as server, (self.stage / "vm.log").open("wb") as log:
            server.bind(address)
            server.listen(1)
            server.settimeout(120)
            self.vm = subprocess.Popen([self.xsh, self.kit / "boot.xsh", "--", address, str(MEGABYTES), str(GUEST_SECONDS)], cwd=self.stage,
                                       stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            try:
                self.line, _ = server.accept()
            except BaseException as error:
                self.__exit__()
                if isinstance(error, TimeoutError):
                    raise LostCall("the guest did not start") from error
                raise
        self.line.settimeout(COMMAND_SECONDS)
        self.answers = self.line.makefile("rb")
        return self

    def __exit__(self, *_) -> None:
        if self.line:
            self.line.close()
        if self.answers:
            self.answers.close()
        self.vm.terminate()
        try:
            self.vm.wait(20)
        except subprocess.TimeoutExpired:
            self.vm.kill()
            self.vm.wait()
        self.room.cleanup()
        shutil.rmtree(self.stage / "image", ignore_errors=True)
        (self.stage / "guest.cpio").unlink(missing_ok=True)

    def run(self, command: str) -> tuple[int, str]:
        try:
            self.line.sendall(base64.b64encode(command.encode()) + b"\n")
            answer = self.answers.readline(2_000_000)
        except OSError as error:
            raise LostCall(f"the guest stopped answering: {error}") from error
        status, separator, output = answer.rstrip(b"\n").partition(b" ")
        if not separator or not answer.endswith(b"\n"):
            raise LostCall(f"the guest answered {answer[:80]!r}")
        try:
            return int(status), base64.b64decode(output, validate=True).decode(errors="replace")
        except ValueError as error:
            raise LostCall(f"the guest answered {answer[:80]!r}") from error


def clip(output: str) -> str:
    if len(output) <= SHOWN:
        return output
    half = SHOWN // 2
    return f"{output[:half]}\n[{len(output) - SHOWN} characters not shown]\n{output[-half:]}"


def parsed(reply: str) -> str | None:
    """The one command of a reply, or None when it says that the work is done; ValueError says what is wrong with it."""
    commands = COMMAND.findall(reply)
    done = re.search(r"<done/>\s*$", COMMAND.sub("", reply))
    if len(commands) == 1 and not done:
        return commands[0].strip("\n")
    if done and not commands:
        return None
    raise ValueError(f"Nothing ran: the reply has {len(commands)} commands{' and says that you are done' if done else ''}. "
                     "Send one <command> block, or <done/> without a command.")


def prompt(guide: str, text: str, steps: list[Step]) -> str:
    parts = [RULES, f"# Guide to XSH\n\n{guide}", f"# Ticket\n\n{text}"]
    parts += [f"# Your reply {number}\n\n{step.reply}\n\n# Result {number}\n\n{step.shown}" for number, step in enumerate(steps, 1)]
    return "\n\n".join([*parts, f"# Now\n\nWrite reply {len(steps) + 1} of {REPLIES}.\n"])


def converse(guest: Guest, ask: Callable[[str], str], guide: str, text: str, steps: list[Step]) -> str:
    """Take replies and run their commands until the author is done or has used all replies."""
    while len(steps) < REPLIES:
        reply = ask(prompt(guide, text, steps))
        try:
            command = parsed(reply)
        except ValueError as error:
            steps.append(Step(reply, None, str(error)))
            continue
        if command is None:
            steps.append(Step(reply, None, ""))
            return "done"
        status, output = guest.run(command)
        steps.append(Step(reply, command, f"Exit status {status}.\n\n{clip(output)}"))
    return "out of replies"


def patch_of(guest: Guest) -> str:
    status, diff = guest.run("git add -A && git diff --cached --no-ext-diff --no-color --binary base")
    if status or len(diff) >= 1_000_000:
        raise LostCall(f"the guest returned no usable patch: {diff[-300:]}")
    return diff


def judge(toolchain: Path, base: Path, tree: Path, ticket: dict, patch: str, work: Path) -> fleet.Judged:
    """Apply the patch to the base commit, put the fix's tests in place, and run them."""
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    (work / "patch.diff").write_text(patch)
    stage = fleet.offline(JUDGE, toolchain, tree, ticket, work, "-v", f"{base}:/base:ro", "-e", f"TESTS={' '.join(ticket['tests'])}")
    if stage == "unapplied":
        raise LostCall(f"the patch does not apply to its own base: {(work / 'apply.log').read_text()[:300]}")
    return fleet.tested(ticket, work)


@dataclass
class Bench:
    out: Path
    kit: Path
    xsh: Path
    toolchain: Path
    guide: str
    trees: dict[str, Path]
    bases: dict[str, Path]

    def trial(self, ticket: dict, text: str, author: fleet.Author, turn: str) -> Trial:
        name = ticket["name"]
        trial, stage, steps = Trial(name), self.out / "trials" / (name + turn), []

        def ask(question: str) -> str:
            started = time.monotonic()
            reply, used, made = author.ask(f"{name}{turn}-{len(steps) + 1:02}", question)
            trial.author_seconds += time.monotonic() - started
            trial.input_tokens += used
            trial.output_tokens += made
            return reply

        try:
            with Guest(self.kit, self.xsh, stage, self.bases[name]) as guest:
                trial.outcome = converse(guest, ask, self.guide, text, steps)
                patch = patch_of(guest)
        finally:
            (stage / "steps.json").write_text(json.dumps([asdict(step) for step in steps], indent=1))
        trial.replies = len(steps)
        (stage / "patch.diff").write_text(patch)
        trial.changed = re.findall(r"^diff --git a/(\S+)", patch, re.M)
        if not patch:
            trial.verdict = "no patch"
        else:
            judged = judge(self.toolchain, self.bases[name], self.trees[name], ticket, patch, stage / "judge")
            trial.verdict = judged.verdict if trial.outcome == "done" else f"unfinished, {judged.verdict}"
        return trial

    def run(self, ticket: dict, text: str, author: fleet.Author) -> Trial:
        """One trial. A trial lost to the provider or the runner runs once more."""
        started, lost = time.monotonic(), None
        for turn in ("", "-again"):
            try:
                trial = self.trial(ticket, text, author, turn)
                break
            except LostCall as error:
                lost = f"{lost}; {error}" if lost else str(error)
                trial = Trial(ticket["name"])
        trial.lost, trial.seconds = lost, time.monotonic() - started
        return trial

    def validate(self, ticket: dict, repository: Path) -> bool:
        """Without a model: the old tests pass in the guest, and the shipped fix comes back from it as an accepted patch."""
        name, stage = ticket["name"], self.out / "validate" / ticket["name"]
        module = fleet.shown(repository, ticket["fix"], ticket["module"])
        tests = [Path(test).name if ticket["cwd"] != "." else test for test in ticket["tests"]]
        replies = iter([
            f"<command>\nbase64 -d >{ticket['module']} <<'END'\n{base64.encodebytes(module).decode()}END\n</command>",
            "<done/>"])
        with Guest(self.kit, self.xsh, stage, self.bases[name]) as guest:
            _, probe = guest.run("ip route; ls -d /Users /dev/vd* /sys/class/net/eth* 2>/dev/null; id -u; git status --short; free -m | sed -n 2p")
            _, events = guest.run(f"cd {ticket['cwd']} && xsht test -j 2 --events-jsonl /tmp/events.jsonl {' '.join(tests)} >/tmp/log 2>&1; cat /tmp/events.jsonl")
            outcome = converse(guest, lambda _: next(replies), "", "", [])
            patch = patch_of(guest)
        rows = [json.loads(line) for line in events.splitlines() if line.startswith("{")]
        passed = {row["case_id"] for row in rows if row["event"] == "case_finished" and row["outcome"] == "passed"}
        old = "".join((self.bases[name] / test).read_text() for test in ticket["tests"])
        broken = [case for case in ticket["must_keep_passing"] if case not in passed and case.split("::")[1] in old]
        judged = judge(self.toolchain, self.bases[name], self.trees[name], ticket, patch, stage / "judge")
        print(name, outcome, judged.verdict, "in the guest", f"{len(broken)} of {len(ticket['must_keep_passing'])} fail", broken[:3],
              json.dumps(probe), flush=True)
        return judged.verdict == Verdict.ACCEPTED and not broken


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("validate", "run"), help="check guest and judge without a model; ask the author")
    parser.add_argument("out", type=Path, help="private output directory; an interrupted run resumes in it")
    parser.add_argument("--toolchain", type=Path, required=True, help="directory with the registered Linux arm64 xsh and xsht")
    parser.add_argument("--repositories", type=Path, required=True, help="directory with the stuff, buildlib and laputa checkouts")
    parser.add_argument("--kit", type=Path, required=True, help="a kit from bench/codemode/guest/prepare.xsh")
    parser.add_argument("--xsh", type=Path, required=True, help="a native xsh that runs the kit's boot script")
    parser.add_argument("--ticket", action="append", default=[], help="only this ticket")
    options = parser.parse_args()
    os.umask(0o022)
    out, toolchain = options.out.resolve(), options.toolchain.resolve()
    out.mkdir(parents=True, exist_ok=True)
    tickets = json.loads((fleet.LAB / "tasks/fleet-tickets.json").read_text())
    texts, guide = fleet.texts(), fleet.guides(toolchain, out)["B"]
    tickets = [ticket for ticket in tickets if not options.ticket or ticket["name"] in options.ticket]
    prepare(out / "kit", options.kit.resolve(), toolchain)
    trees = {ticket["name"]: fleet.export(options.repositories, ticket, out) for ticket in tickets}
    bases = {ticket["name"]: export(options.repositories, ticket, out) for ticket in tickets}
    bench = Bench(out, out / "kit", options.xsh.resolve(), toolchain, guide, trees, bases)
    if options.mode == "validate":
        good = sum([bench.validate(ticket, options.repositories / ticket["repository"].split("/")[1]) for ticket in tickets])
        print(f"{good} of {len(tickets)} tickets work in the guest")
        raise SystemExit(good != len(tickets))

    results, author = out / "results.jsonl", fleet.Author(out, SYSTEM, CALL_LIMIT)
    rows = [json.loads(line) for line in results.read_text().splitlines()] if results.exists() else []
    done = {row["ticket"] for row in rows if row["verdict"]}
    for ticket in tickets:
        if ticket["name"] in done:
            continue
        try:
            trial = bench.run(ticket, texts[ticket["name"]], author)
        except fleet.BudgetSpent:
            raise SystemExit("the call budget is spent")
        with results.open("a") as stream:
            stream.write(json.dumps(asdict(trial)) + "\n")
        print(trial.ticket, trial.verdict or f"lost: {trial.lost}", trial.replies, "replies", f"{trial.seconds:.0f}s", flush=True)
        if trial.verdict is None:
            raise SystemExit("a trial was lost twice: find the cause before the next one")


if __name__ == "__main__":
    main()
