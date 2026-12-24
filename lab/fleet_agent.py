"""Let a hosted model repair fleet repositories from inside a disposable guest and judge its patches offline.

The author on the host has no tools: each reply is text that holds one command. The command runs only in a guest without
network, disk or host directory. A second reader, also without tools, compares each patch with its ticket before the author is done.
The design and the decision rule are in lab/evidence/refresh/2026-12-24-fleet-reader.md.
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
import uuid

import fleet_tickets as fleet
from fleet_tickets import LostCall, Verdict

KIT = {
    "vm.xsh": "3980d97d2f9a62d1b09ba0c9fa49ad821b28afc23270ec981168675568525962",
    "Image": "d2c654b11ff8be128a8007e6183663f482b42cff6b7f4a7eec09f677c8f4f60d",
    "root/bin/busybox": "5cedfa78664f5f3dc5e0bb41d95b48aeda0f4583b46447783e5361f5b091e0cc",
}
UNUSED = ("root/.rustup", "root/.cargo", "opt/llvm", "dev", "proc", "sys", ".dockerenv")
AUTHORS = {"ember": fleet.Author, "luna": fleet.Luna}
CALL_LIMIT = 700
REPLIES = 32
READINGS = 2
MEGABYTES = 3072
GUEST_SECONDS = 10_800
COMMAND_SECONDS = 420
SHOWN = 10_000
COMMAND = re.compile(r"<command>(.*?)</command>", re.S)
MISCLOSED = re.compile(r"</\w+:parameter>\s*(</[\w:]+>\s*)*$")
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

READER = "You review patches. You compare a patch with its ticket and report defects. You have no tools."
READING = """Below are a maintenance ticket, a patch that another engineer wrote for it, and the files the patch changes as they were before.
The program is written in XSH. The guide explains the language. The patch passes the tests its author ran, and tests miss things.

Report only defects you can show, of these two kinds:

1. **Beyond the ticket.** The patch changes behaviour that the ticket does not ask to change: another caller or case now gets a different result, a check
   becomes wider or narrower, or something is removed or deleted that was kept before. Name the behaviour before and after.
2. **Ticket not met.** A statement of the ticket does not hold for some input. Go through the ticket sentence by sentence, and think of input the tests may
   leave out. Name the input, the result, and the statement.

Do not report style, naming, missing comments, or what the ticket leaves open. Do not suggest more features. A longer patch than needed is not a defect.

For each defect write one short paragraph that starts with "- ". When there is none, reply with exactly: No defects."""

JUDGE = r"""
as_author() { setpriv --reuid 502 --regid 20 --clear-groups --no-new-privs "$@"; }
as_author sh -c '
{ cp -R /base /tmp/repo && cd /tmp/repo && git init -q . && git add -A -f && git -c user.name=a -c user.email=a@a commit -qm base; } || exit 1
git apply --whitespace=nowarn /patch.diff || exit 3
for test in $TESTS; do mkdir -p "$(dirname "$test")" && rm -rf "$test" && cp "/tree/$test" "$test" || exit 3; done
if test -n "$ADDED"; then
    mkdir -p "$(dirname "$ADDED")" && cp /added.xsh "$ADDED" || exit 1
    if test -n "$LISTED"; then printf "  %s\n" "$ADDED" >> xsht-config.ini; fi
fi
cd "$TEST_CWD" || exit 3'
case $? in 0) ;; 3) echo @unapplied; exit 0 ;; *) exit 1 ;; esac
cp /usr/local/bin/xsh /usr/local/bin/xsht /runner && chmod 755 /runner/xsh && chmod 711 /runner/xsht || exit 1
cd "/tmp/repo/$TEST_CWD"
{ timeout -k 5 420 setpriv --reuid 502 --regid 20 --clear-groups --no-new-privs /runner/xsht test -j 2 --events-jsonl /tmp/events.jsonl "$@" 2>&1
  status=$?
  as_author sh -c 'kill -KILL -1' 2>/dev/null
  printf '\n@judged %s\n' "$status"; } | cat
timeout 20 cat /tmp/events.jsonl 2>/dev/null
exit 0
"""
JUDGED = re.compile(r"^@judged (\d+)\n", re.M)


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
    first_verdict: str | None = None
    readings: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    author_seconds: float = 0
    seconds: float = 0
    lost: str | None = None
    session: bool = False
    author: str = "ember"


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
    shutil.copy(fleet.LAB / "guest/repository", partial / "root/agent")
    shutil.copy(fleet.LAB / "guest/hands", partial / "root/hands")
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
    if "</command>" not in reply:
        reply = MISCLOSED.sub("</command>", reply)
    commands = COMMAND.findall(reply)
    done = re.search(r"<done/>\s*$", COMMAND.sub("", reply))
    if len(commands) == 1 and not done:
        return commands[0].strip("\n")
    if done and "<command>" not in reply:
        return None
    raise ValueError(f"Nothing ran: the reply has {len(commands)} commands{' and says that you are done' if done else ''}. "
                     "Send one <command> block, or <done/> without a command.")


def prompt(guide: str, text: str, steps: list[Step]) -> str:
    parts = [RULES, f"# Guide to XSH\n\n{guide}", f"# Ticket\n\n{text}"]
    parts += [f"# Your reply {number}\n\n{step.reply}\n\n# Result {number}\n\n{step.shown}" for number, step in enumerate(steps, 1)]
    return "\n\n".join([*parts, f"# Now\n\nWrite reply {len(steps) + 1} of {REPLIES}.\n"])


def news(steps: list[Step]) -> str:
    """What the author has not seen yet when the CLI keeps the exchange."""
    return f"# Result {len(steps)}\n\n{steps[-1].shown}\n\n# Now\n\nWrite reply {len(steps) + 1} of {REPLIES}.\n"


def converse(guest: Guest, ask: Callable[[str], str], guide: str, text: str, steps: list[Step], read: Callable[[], str | None] = lambda: None,
             session: bool = False) -> str:
    """Take replies and run their commands until the author is done and a reader has no findings, or all replies are used."""
    while len(steps) < REPLIES:
        reply = ask(news(steps) if session and steps else prompt(guide, text, steps))
        try:
            command = parsed(reply)
        except ValueError as error:
            steps.append(Step(reply, None, str(error)))
            continue
        if command is None:
            findings = read() if len(steps) + 1 < REPLIES else None
            steps.append(Step(reply, None, findings or ""))
            if findings is None:
                return "done"
            continue
        status, output = guest.run(command)
        steps.append(Step(reply, command, f"Exit status {status}.\n\n{clip(output)}"))
    return "out of replies"


def patch_of(guest: Guest) -> str | None:
    """The work so far as a diff; None when the author left a repository that gives none."""
    status, diff = guest.run("export GIT_INDEX_FILE=/tmp/patch-index && git read-tree base && git add -A && "
                             "git diff --cached --no-ext-diff --no-color --no-renames --binary --src-prefix=a/ --dst-prefix=b/ base")
    return None if status or len(diff) >= 1_000_000 else diff


def reading(guide: str, text: str, patch: str, base: Path, earlier: list[str]) -> str:
    """What the second reader sees. It learns nothing about the hidden tests or the shipped fix."""
    changed = [name for name in re.findall(r"^diff --git a/(\S+) b/\1$", patch, re.M) if (base / name).resolve().is_relative_to(base.resolve())]
    names = [name for name in changed if (base / name).is_file() and "test" not in name]
    before = "\n\n".join(f"## {name}\n\n~~~\n{(base / name).read_text(errors='replace')[:120_000]}\n~~~" for name in names)
    findings = "".join(f"\n\n# Findings on an earlier version of this patch\n\nThe author knows them. Never report the opposite of one.\n\n{reply}" for reply in earlier)
    return (f"{READING}\n\n# Guide to XSH\n\n{guide}\n\n# Ticket\n\n{text}{findings}\n\n# Patch\n\n~~~diff\n{patch[:200_000]}\n~~~\n\n"
            f"# Files before the patch\n\nTest files are not shown here.\n\n{before}\n")


def found(reply: str) -> str | None:
    """The reader's findings as the author sees them, or None when there are none."""
    if re.search(r"^\W*no defects\W*$", reply, re.I | re.M) and not re.search(r"^- ", reply, re.M):
        return None
    return (f"You are not done yet. A second engineer compared your patch with the ticket and reports:\n\n{reply.strip()}\n\n"
            "They may be wrong. Check each point against the ticket and the code, and fix the ones that are right. Where your patch changes more than the "
            "ticket asks, take that part back. Then run the tests again and reply with <done/>.")


def judge(toolchain: Path, base: Path, tree: Path, ticket: dict, patch: str, work: Path) -> fleet.Judged:
    """Apply the patch to the base commit, put the fix's tests in place, and run them, with the test this lab added after a review if there is one.

    Patched code runs as the test runner's user and could rewrite the events file or stop the runner. It cannot take back what the runner has printed or
    change the exit status, which another user reports. All three must agree. The runner's file is not readable for its own user, so Linux lets no
    process of that user into the runner's memory.
    """
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    (work / "patch.diff").write_text(patch)
    added = ticket.get("added_test")
    if added:
        ticket = ticket | {key: ticket[key] + added[key] for key in ("must_start_passing", "must_keep_passing")}
    tests = [Path(test).name if ticket["cwd"] != "." else test for test in [*ticket["tests"], *([added["path"]] if added else [])]]
    name = "fleet-agent-" + uuid.uuid4().hex[:12]
    command = ["docker", "run", "--rm", "--name", name, "--network", "none", "--cap-drop", "ALL", "--cpus", "3", "--memory", "3g",
               "--pids-limit", "1024", "--read-only", "--user", "0:0", "--cap-add", "SETUID", "--cap-add", "SETGID", "--cap-add", "KILL", "--tmpfs", "/tmp:rw,exec,size=1500m,mode=1777",
               "--tmpfs", "/runner:rw,exec,size=200m,mode=755", "-e", "HOME=/tmp",
               "-e", "TMPDIR=/tmp", "-e", f"TEST_CWD={ticket['cwd']}", "-e", f"TESTS={' '.join(ticket['tests'])}",
               "-e", f"ADDED={added['path'] if added else ''}", "-e", f"LISTED={'yes' if added and added['listed'] else ''}",
               *(["-v", f"{fleet.LAB / 'tasks/added-tests' / (ticket['name'] + '.xsh')}:/added.xsh:ro"] if added else []),
               "-v", f"{toolchain}/xsh:/usr/local/bin/xsh:ro", "-v", f"{toolchain}/xsht:/usr/local/bin/xsht:ro", "-v", f"{tree}:/tree:ro",
               "-v", f"{base}:/base:ro", "-v", f"{work / 'patch.diff'}:/patch.diff:ro", fleet.IMAGE, "sh", "-c", JUDGE, "judge", *tests]
    try:
        run = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=900)
    except subprocess.TimeoutExpired as error:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        raise LostCall("the judge did not finish") from error
    console, *rest = JUDGED.split(run.stdout)
    (work / "test.log").write_text(console)
    (work / "events.jsonl").write_text(rest[-1] if rest else "")
    if run.returncode:
        raise LostCall(f"the judge failed: {run.stderr[-500:]}")
    if run.stdout == "@unapplied\n":
        return fleet.Judged(Verdict.DOES_NOT_APPLY)
    if problem := tampered(run.stdout):
        return fleet.Judged(Verdict.BROKEN_TEST, problem)
    return fleet.tested(ticket, work)


def tampered(output: str) -> str | None:
    """Why a judge's output cannot come from one undisturbed run, or None."""
    parts = JUDGED.split(output)
    if len(parts) != 3:
        return "the run did not end once"
    console, status, events = parts
    try:
        cases = [(row["case_id"], row["outcome"]) for row in map(json.loads, events.splitlines()) if row["event"] == "case_finished"]
    except (ValueError, TypeError, KeyError):
        return "the events cannot be read"
    if len(cases) != len({name for name, _ in cases}):
        return "a test finished twice"
    for name, outcome in cases:
        if outcome == "passed" and (console.count(f"{name} ... ok") != 1 or f"{name} ... FAILED" in console):
            return f"{name} passed in the events but not on the console"
    if int(status) != any(outcome not in ("passed", "skipped") for _, outcome in cases):
        return f"the test runner ended with {status}, which does not fit its results"
    return None


@dataclass
class Bench:
    out: Path
    kit: Path
    xsh: Path
    toolchain: Path
    guide: str
    trees: dict[str, Path]
    bases: dict[str, Path]
    session: bool = False
    author: str = "ember"

    def trial(self, ticket: dict, text: str, author: fleet.Calls, reader: fleet.Calls, turn: str) -> Trial:
        name = ticket["name"]
        trial, stage, steps = Trial(name, session=self.session, author=self.author), self.out / "trials" / (name + turn), []
        first: list[str | None] = []

        session = [str(uuid.uuid4())] if self.session else []

        def ask(who: fleet.Calls, call: str, question: str, *kept: str) -> str:
            started = time.monotonic()
            reply, used, made = who.ask(f"{name}{turn}-{call}", question, *kept)
            trial.author_seconds += time.monotonic() - started
            trial.input_tokens += used
            trial.output_tokens += made
            return reply

        def read() -> str | None:
            patch = patch_of(guest)
            first.append(patch)
            if not patch or len(trial.readings) == READINGS:
                return None
            reply = ask(reader, f"reader-{len(trial.readings) + 1}", reading(self.guide, text, patch, self.bases[name], trial.readings))
            trial.readings.append(reply)
            return found(reply)

        try:
            with Guest(self.kit, self.xsh, stage, self.bases[name]) as guest:
                trial.outcome = converse(guest, lambda question: ask(author, f"{len(steps) + 1:02}", question, *session), self.guide, text, steps, read,
                                         self.session)
                patch = patch_of(guest) or ""
        finally:
            (stage / "steps.json").write_text(json.dumps([asdict(step) for step in steps], indent=1))
        trial.replies = len(steps)
        (stage / "patch.diff").write_text(patch)
        (stage / "first.diff").write_text(first[0] or "" if first else patch)
        trial.changed = re.findall(r"^diff --git a/(\S+)", patch, re.M)
        trial.verdict = self.verdict(ticket, patch, stage / "judge") if trial.outcome == "done" else trial.outcome
        if first:
            trial.first_verdict = trial.verdict if first[0] == patch and trial.outcome == "done" else self.verdict(ticket, first[0] or "", stage / "judge-first")
        return trial

    def verdict(self, ticket: dict, patch: str, work: Path) -> str:
        name = ticket["name"]
        return judge(self.toolchain, self.bases[name], self.trees[name], ticket, patch, work).verdict if patch else "no patch"

    def run(self, ticket: dict, text: str, author: fleet.Calls, reader: fleet.Calls) -> Trial:
        """One trial. A trial lost to the provider or the runner runs once more."""
        started, lost = time.monotonic(), None
        for turn in ("", "-again"):
            try:
                trial = self.trial(ticket, text, author, reader, turn)
                break
            except LostCall as error:
                lost = f"{lost}; {error}" if lost else str(error)
                trial = Trial(ticket["name"], session=self.session, author=self.author)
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
            patch = patch_of(guest) or ""
        rows = [json.loads(line) for line in events.splitlines() if line.startswith("{")]
        passed = {row["case_id"] for row in rows if row["event"] == "case_finished" and row["outcome"] == "passed"}
        old = "".join((self.bases[name] / test).read_text() for test in ticket["tests"] if (self.bases[name] / test).exists())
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
    parser.add_argument("--set", choices=("fleet-tickets", "fleet-tickets-2"), default="fleet-tickets-2", help="the tickets in lab/tasks")
    parser.add_argument("--ticket", action="append", default=[], help="only this ticket")
    parser.add_argument("--session", action="store_true", help="keep each exchange, instead of sending all of it as new text with every reply")
    parser.add_argument("--author", choices=AUTHORS, default="ember", help="the model that writes and reads; luna spends API credits")
    options = parser.parse_args()
    if options.author == "luna" and not options.session:
        parser.error("luna needs --session: without it no input is read from the cache")
    os.umask(0o022)
    out, toolchain = options.out.resolve(), options.toolchain.resolve()
    out.mkdir(parents=True, exist_ok=True)
    tickets = json.loads((fleet.LAB / f"tasks/{options.set}.json").read_text())
    texts, guide = fleet.texts(options.set.replace("tickets", "ticket-texts")), fleet.guides(toolchain, out)["B"]
    tickets = [ticket for ticket in tickets if not options.ticket or ticket["name"] in options.ticket]
    prepare(out / "kit", options.kit.resolve(), toolchain)
    trees = {ticket["name"]: fleet.export(options.repositories, ticket, out) for ticket in tickets}
    bases = {ticket["name"]: export(options.repositories, ticket, out) for ticket in tickets}
    bench = Bench(out, out / "kit", options.xsh.resolve(), toolchain, guide, trees, bases, options.session, options.author)
    if options.mode == "validate":
        good = sum([bench.validate(ticket, options.repositories / ticket["repository"].split("/")[1]) for ticket in tickets])
        print(f"{good} of {len(tickets)} tickets work in the guest")
        raise SystemExit(good != len(tickets))

    results = out / "results.jsonl"
    rows = [json.loads(line) for line in results.read_text().splitlines()] if results.exists() else []
    if any((row.get("session", False), row.get("author", "ember")) != (options.session, options.author) for row in rows):
        raise SystemExit(f"{results} holds trials of another author or session setting")
    model = AUTHORS[options.author]
    author, reader = model(out, SYSTEM, CALL_LIMIT), model(out, READER, CALL_LIMIT)
    done = {row["ticket"] for row in rows if row["verdict"]}
    for ticket in tickets:
        if ticket["name"] in done:
            continue
        try:
            trial = bench.run(ticket, texts[ticket["name"]], author, reader)
        except fleet.BudgetSpent:
            raise SystemExit("the call budget is spent")
        with results.open("a") as stream:
            stream.write(json.dumps(asdict(trial)) + "\n")
        print(trial.ticket, trial.verdict or f"lost: {trial.lost}", trial.replies, "replies", f"{trial.seconds:.0f}s", flush=True)
        if trial.verdict is None:
            raise SystemExit("a trial was lost twice: find the cause before the next one")


if __name__ == "__main__":
    main()
