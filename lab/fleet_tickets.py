"""Ask Muse Ember to repair 20 fleet modules and judge its patches offline.

The author gets text and returns text: it has no tools. Its patches run only in a container without network or capabilities.
The design and the decision rule are in lab/evidence/refresh/2026-12-24-fleet-tickets.md.
"""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from enum import StrEnum
import hashlib
from http.client import HTTPException
import json
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
import uuid

LAB = Path(__file__).parent
IMAGE = "oci.17166969.xyz/xsh/test@sha256:fed05abfa97c947798fd88621278a2ecd9c7334a840ac638a2c7719b461bb0c6"
DIGESTS = {
    "xsh": "6d0e6732ec641855360085dfa9b2b147d9236d214b8c8038ada73cf51f307cf7",
    "xsht": "f0657d495f1c4c8ca7cde3d062fdfd72a85a4e46e8fe8d87eece0358744c17f4",
    "B": "3b79482a0b67b7e9f7f791d41b4e38d22cd0a527d83772da40b45382cb2dd816",
    "C": "e08049a90c00ca859570c45a3886ef7bc92ad2e91e7d5a4afcd77c05d81013f5",
}
MODEL = "muse-ember-1.1"
SYSTEM = "You repair one module of a program written in XSH. Reply with replacement blocks only."
ISOLATION = ["--preset", "empty", "--disable-web-tools", "--disable-reminders", "--disable-request-user-input", "--disable-shell",
             "--disable-write", "--no-session-log", "--no-foreign-personal-context", "--contributor-mode", "off",
             "--max-model-steps", "1", "-c", 'skills.activation.default="off"']
LUNA = "gpt-6-luna"
SOL = "gpt-6.2-sol"
RESPONSES = "https://api.openai.com/v1/responses"
RETRY_SECONDS = (5, 20, 60)
LONGEST_ANSWER = 32_000
CALL_LIMIT = 240
ATTEMPTS = 3
AUTHOR_SECONDS = 900
FEEDBACK_LIMIT = 6000
BLOCK = re.compile(r"^<{7} SEARCH\n(.*?)^={7}\n(.*?)^>{7} REPLACE[ \t]*$", re.S | re.M)
FORMAT = f"""Reply with one or more blocks in this form, and nothing else:

{"<" * 7} SEARCH
lines copied exactly from the original module
{"=" * 7}
the lines that replace them
{">" * 7} REPLACE

Each SEARCH part must be whole lines that occur exactly once in the original module. Change only what the ticket needs."""


class Verdict(StrEnum):
    ACCEPTED = "accepted"
    DOES_NOT_APPLY = "does not apply"
    CHECKER = "checker"
    BROKEN_TEST = "broken test"
    HIDDEN_TEST = "hidden test"


class LostCall(Exception):
    """The provider or the runner failed, so the trial says nothing about the author."""


class BudgetSpent(Exception):
    """The registered number of author calls is used up."""


@dataclass(frozen=True)
class Judged:
    verdict: Verdict
    feedback: str = ""
    repaired: bool = False


@dataclass
class Trial:
    ticket: str
    arm: str
    sample: int
    verdict: Verdict | None = None
    attempts: int = 0
    verdicts: list[str] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    author_seconds: float = 0
    seconds: float = 0
    lost: str | None = None


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def texts(name: str = "fleet-ticket-texts") -> dict[str, str]:
    parts = re.split(r"^## (\S+)\n", (LAB / f"tasks/{name}.md").read_text(), flags=re.M)
    return {name: body.strip() for name, body in zip(parts[1::2], parts[2::2])}


def apply(module: str, reply: str) -> str:
    """The module with every replacement of the reply, each found in the original; ValueError says which does not apply."""
    blocks = BLOCK.findall(reply)
    if not blocks:
        raise ValueError("the reply has no replacement block")
    spans = []
    for number, (old, new) in enumerate(blocks, 1):
        places = [match.start() for match in re.finditer("^" + re.escape(old), module, re.M)] if old.strip() else []
        if len(places) != 1:
            raise ValueError(f"the SEARCH part of block {number} occurs {len(places)} times in the original module, not once")
        spans.append((places[0], places[0] + len(old), new))
    spans.sort()
    if any(left[1] > right[0] for left, right in zip(spans, spans[1:])):
        raise ValueError("two SEARCH parts overlap")
    result, at = "", 0
    for start, end, new in spans:
        result += module[at:start] + new
        at = end
    return result + module[at:]


def declarations(source: str) -> str:
    """The exported declarations of a module with their documentation, and functions without their bodies."""
    shown, comment, lines = [], [], source.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        if line.startswith("## "):
            comment.append(line)
            continue
        if line.startswith("export "):
            taken, depth = [line], 0
            function = re.match(r"export (pure|proc|stream|test)\b", line)
            while True:
                depth += sum(map(taken[-1].count, "([{")) - sum(map(taken[-1].count, ")]}"))
                body = function and taken[-1].rstrip().endswith("{")
                if body or depth <= 0 or index == len(lines):
                    break
                taken.append(lines[index])
                index += 1
            if function:
                taken[-1] = taken[-1].rstrip().removesuffix("{").rstrip()
            shown += comment + [text[:300] for text in taken]
        comment = []
    return "\n".join(shown)


def imported(tree: Path, module: str) -> str:
    """The interface of every module that the given one imports from its own repository."""
    source, found = (tree / module).read_text(), []
    for name in re.findall(r"^use ([\w.]+)", source, re.M):
        relative = name.replace(".", "/") + ".xsh"
        for root in ((tree / module).parent, tree, tree / "xsh", tree / "src/buildlib/xsh"):
            if (root / relative).is_file():
                found.append(f"### {name}\n\n~~~xsh\n{declarations((root / relative).read_text())}\n~~~")
                break
    return "\n\n".join(found) or "None."


def prompt(guide: str, ticket: dict, text: str, tree: Path, earlier: tuple[str, str] | None) -> str:
    module = ticket["module"]
    parts = [f"# Guide to XSH\n\n{guide}", f"# Ticket\n\n{text}", f"# The module: {module}\n\n~~~xsh\n{(tree / module).read_text()}~~~",
             f"# Exported by the modules it imports\n\n{imported(tree, module)}"]
    if earlier:
        parts.append(f"# Your previous reply\n\n{earlier[0]}\n\n# What went wrong with it\n\n{earlier[1]}\n\n"
                     "Reply again with every block that is needed. The blocks apply to the original module above, not to your previous reply.")
    return "\n\n".join([*parts, f"# Reply\n\n{FORMAT}\n"])


def reply_from(stdout: str) -> tuple[str, int, int]:
    """The text and token counts in Muse's records; LostCall when the call did not complete as one answer without tools."""
    records = [json.loads(line) for line in stdout.splitlines() if line.startswith("{")]
    text, usage, models = None, [0, 0], set()
    for record in records:
        kind, body = record.get("payload_type", ""), record.get("payload") or {}
        task = (body.get("event") or {}).get("task_kind", "")
        if "tool" in kind or (kind == "task.lifecycle.proposed" and not task.startswith("model.")):
            raise LostCall(f"the author used a tool: {task or kind}")
        if kind == "run.usage":
            for entry in body.get("models", []):
                usage[0] += entry.get("input_tokens", 0)
                usage[1] += entry.get("output_tokens", 0)
                models.add(entry.get("model"))
        if kind.startswith("run.terminal."):
            if body.get("terminal") != "completed":
                raise LostCall(f"the call ended {body.get('terminal')}: {body.get('reason', '')}")
            text = body.get("text", "")
    if text is None:
        raise LostCall("the call has no final record")
    if models != {MODEL}:
        raise LostCall(f"the call reports the models {sorted(map(str, models))}")
    return text, *usage


@dataclass(frozen=True)
class Answer:
    text: str
    kept: list[dict]
    input_tokens: int
    output_tokens: int


def answer_from(response: object, model: str = LUNA) -> Answer:
    """What a Responses API answer says; LostCall when it is not one whole answer of the model that was asked.

    One answer can hold several messages, and Luna sometimes repeats its command in each of them. The answer ends with the first
    message that holds a command, because the model wrote the rest without seeing the result. In the kept exchange that message is the final
    answer. Left as commentary, it teaches Luna to send more and more commentary.
    """
    try:
        if response["model"] != model:
            raise LostCall(f"the call reports the model {response['model']}")
        text, kept = "", []
        for item in response["output"]:
            if item["type"] not in ("reasoning", "message"):
                raise LostCall(f"the author used a tool: {item['type']}")
            kept.append(item)
            if item["type"] == "message":
                text += "".join(part["text"] if part["type"] == "output_text" else part["refusal"] for part in item["content"]) + "\n"
                if "</command>" in text:
                    kept[-1] = item | dict(phase="final_answer")
                    break
        if response["status"] != "completed" and not (response["status"] == "incomplete" and "</command>" in text):
            raise LostCall(f"the call ended {response['status']}: {response.get('incomplete_details')}")
        return Answer(text, kept, int(response["usage"]["input_tokens"]), int(response["usage"]["output_tokens"]))
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise LostCall(f"the API's answer has another shape: {type(error).__name__}") from None


class Calls:
    """The record of every call of a run, which also enforces the registered number of calls."""

    def __init__(self, out: Path, system: str = SYSTEM, limit: int = CALL_LIMIT):
        self.out, self.system, self.limit, self.lock = out, system, limit, threading.Lock()
        (out / "calls").mkdir(parents=True, exist_ok=True)

    def begin(self, name: str, text: str) -> Path:
        call = self.out / "calls" / name
        with self.lock:
            if sum(1 for _ in self.out.glob("calls/*")) >= self.limit:
                raise BudgetSpent
            if call.exists():
                call.rename(call.with_name(f"interrupted-{uuid.uuid4().hex[:8]}-{name}"))
            call.mkdir()
        (call / "prompt.md").write_text(text)
        return call


class Author(Calls):
    """Muse Ember through the Muse CLI, without tools."""

    def __init__(self, out: Path, system: str = SYSTEM, limit: int = CALL_LIMIT):
        super().__init__(out, system, limit)
        self.config = out / "muse-config"
        (self.config / "muse").mkdir(parents=True, exist_ok=True)
        for name in ("auth.json", ".auth.json.lock"):
            link = self.config / "muse" / name
            if not link.is_symlink():
                link.symlink_to(Path.home() / ".config/muse" / name)

    def ask(self, name: str, text: str, session: str | None = None) -> tuple[str, int, int]:
        """One reply. With a session, the CLI keeps the exchange, so that TEXT holds only what is new and the provider reuses the rest."""
        call = self.begin(name, text)
        room = self.out / "sessions" / session if session else call / "room"
        room.mkdir(parents=True, exist_ok=bool(session))
        environment = dict(HOME=str(Path.home()), PATH=f"{Path.home()}/.local/lib/harness-shims:/opt/homebrew/bin:/usr/bin:/bin",
                           XDG_CONFIG_HOME=str(self.config), MUSE_NO_AUTO_UPDATE="1")
        kept = ["--session-id", session] if session else []
        if session:
            environment |= {name: str(self.out / "sessions" / name) for name in ("XDG_STATE_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME")}
        isolation = [option for option in ISOLATION if not (session and option == "--no-session-log")]
        command = ["muse", "exec", "--json", *isolation, *kept, "--model", MODEL, "--reasoning-effort", "medium", "--workspace", str(room),
                   "-c", f"run.system_prompt={json.dumps(self.system)}", "--prompt-file", str(call / "prompt.md")]
        with (call / "events.jsonl").open("wb") as stdout, (call / "stderr").open("wb") as stderr:
            try:
                status = subprocess.run(command, cwd=room, env=environment, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                        timeout=AUTHOR_SECONDS).returncode
            except subprocess.TimeoutExpired as error:
                raise LostCall(f"no reply in {AUTHOR_SECONDS} s") from error
        if status:
            raise LostCall(f"muse exited {status}: {(call / 'stderr').read_text(errors='replace')[-500:]}")
        return reply_from((call / "events.jsonl").read_text())


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


class Luna(Calls):
    """GPT-6 Luna through the Responses API, paid with API credits. The requests offer no tools, so it can only return text."""

    model = LUNA

    def __init__(self, out: Path, system: str = SYSTEM, limit: int = CALL_LIMIT):
        super().__init__(out, system, limit)
        self.kept: dict[str, list[dict]] = {}
        vault = subprocess.run(["vault", "get", "CODEX_API_KEY"], stdout=subprocess.PIPE, text=True)
        if vault.returncode:
            raise SystemExit("vault does not give CODEX_API_KEY")
        self.key = vault.stdout.strip()

    def ask(self, name: str, text: str, session: str | None = None) -> tuple[str, int, int]:
        """One reply. With a session, this object keeps the exchange, and the provider reads the unchanged start of it from its cache."""
        call = self.begin(name, text)
        items = [*self.kept.get(session, [dict(role="developer", content=self.system)]), dict(role="user", content=text)]
        response = self.send(dict(model=self.model, input=items, reasoning=dict(effort="medium"), store=False, service_tier="default",
                                  max_output_tokens=LONGEST_ANSWER))
        (call / "response.json").write_text(json.dumps(response))
        answer = answer_from(response, self.model)
        if session:
            self.kept[session] = items + answer.kept
        return answer.text, answer.input_tokens, answer.output_tokens

    def send(self, body: dict) -> object:
        request = urllib.request.Request(RESPONSES, json.dumps(body).encode(),
                                         {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
        for wait in (*RETRY_SECONDS, None):
            try:
                with urllib.request.build_opener(NoRedirect).open(request, timeout=AUTHOR_SECONDS) as response:
                    return json.load(response)
            except urllib.error.HTTPError as error:
                try:
                    code = json.load(error)["error"]["code"]
                except (OSError, HTTPException, ValueError, KeyError, TypeError):
                    code = None
                passing = code == "invalid_response" or error.code >= 500 or (error.code == 429 and code != "insufficient_quota")
                if wait is None or not passing:
                    raise LostCall(f"the API answered {error.code} {code}") from None
            except (OSError, HTTPException, ValueError) as error:
                raise LostCall(f"no answer from the API: {type(error).__name__}") from None
            time.sleep(wait)
        raise AssertionError("unreachable")


class Sol(Luna):
    """GPT-6.2 Sol by the same route."""

    model = SOL


JUDGE = r"""
{ cp -R /tree /tmp/repo && cd /tmp/repo && git init -q . && git add -A && git -c user.name=a -c user.email=a@a commit -qm base &&
  cp /work/module.xsh "$MODULE" && [ -d "$TEST_CWD" ]; } || exit 1
if ! timeout 120 xsht check "$MODULE" > /work/check.log 2>&1; then
  timeout 120 xsht lint --fix --only exact "$MODULE" > /work/repair.log 2>&1
  cp "$MODULE" /work/repaired.xsh
  timeout 120 xsht check "$MODULE" > /work/check.log 2>&1 || { echo checker > /work/stage; exit 0; }
fi
cd "$TEST_CWD" && timeout 420 xsht test -j 2 --events-jsonl /work/events.jsonl "$@" > /work/test.log 2>&1
echo tested > /work/stage
"""


def offline(script: str, toolchain: Path, tree: Path, ticket: dict, work: Path, *options: str) -> str:
    """Run a judge script on the tree and return the stage it reached; LostCall when it reached none."""
    tests = [Path(test).name if ticket["cwd"] != "." else test for test in ticket["tests"]]
    name = "fleet-ticket-" + uuid.uuid4().hex[:12]
    command = ["docker", "run", "--rm", "--name", name, "--network", "none", "--cap-drop", "ALL", "--cpus", "3", "--memory", "3g",
               "--pids-limit", "1024", "--user", "502:20", "--tmpfs", "/tmp:rw,exec,size=1500m,mode=1777", "-e", "HOME=/tmp", "-e", "TMPDIR=/tmp",
               "-e", f"MODULE={ticket['module']}", "-e", f"TEST_CWD={ticket['cwd']}", "-v", f"{toolchain}/xsh:/usr/local/bin/xsh:ro",
               "-v", f"{toolchain}/xsht:/usr/local/bin/xsht:ro", "-v", f"{tree}:/tree:ro", "-v", f"{work}:/work", *options, IMAGE,
               "sh", "-c", script, "judge", *tests]
    try:
        run = subprocess.run(command, capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired as error:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        raise LostCall("the judge did not finish") from error
    if run.returncode or not (work / "stage").exists():
        raise LostCall(f"the judge failed: {run.stderr[-500:]}")
    return (work / "stage").read_text().strip()


def judge(toolchain: Path, tree: Path, ticket: dict, module: str, work: Path) -> Judged:
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    (work / "module.xsh").write_text(module)
    stage = offline(JUDGE, toolchain, tree, ticket, work)
    repaired = (work / "repaired.xsh").exists()
    if stage == "checker":
        return Judged(Verdict.CHECKER, "The checker rejects the module:\n\n" + (work / "check.log").read_text()[:FEEDBACK_LIMIT], repaired)
    return tested(ticket, work, repaired)


def tested(ticket: dict, work: Path, repaired: bool = False) -> Judged:
    """The verdict of the test events that a judge script left."""
    events = work / "events.jsonl"
    rows = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    results = {row["case_id"]: row for row in rows if row["event"] == "case_finished"}
    passed = {name for name, row in results.items() if row["outcome"] == "passed"}
    broken = [name for name in ticket["must_keep_passing"] if name not in passed]
    if broken:
        reasons = [f"- {name}: {json.dumps(results[name]['reason']) if name in results else 'did not run'}" for name in broken]
        return Judged(Verdict.BROKEN_TEST, "The checker accepts the module, but these tests passed before and now fail:\n\n"
                      + "\n".join(reasons)[:FEEDBACK_LIMIT], repaired)
    if set(ticket["must_start_passing"]) <= passed:
        return Judged(Verdict.ACCEPTED, repaired=repaired)
    return Judged(Verdict.HIDDEN_TEST, repaired=repaired)


def export(repositories: Path, ticket: dict, out: Path) -> Path:
    """The fix's files with the module put back to its base, as a plain directory."""
    tree, repository = out / "trees" / ticket["name"], repositories / ticket["repository"].split("/")[1]
    if not tree.exists():
        partial = tree.with_suffix(".partial")
        shutil.rmtree(partial, ignore_errors=True)
        partial.mkdir(parents=True)
        archive = subprocess.run(["git", "-C", repository, "archive", ticket["fix"]], check=True, capture_output=True).stdout
        subprocess.run(["tar", "-xf", "-", "-C", partial], input=archive, check=True)
        (partial / ticket["module"]).write_bytes(shown(repository, ticket["base"], ticket["module"]))
        if ticket["config"]:
            (partial / "xsht-config.ini").write_text("module_path = xsh\ntest_roots = " + "\n  ".join(ticket["tests"]) + "\n")
        partial.rename(tree)
    return tree


def shown(repository: Path, revision: str, path: str) -> bytes:
    return subprocess.run(["git", "-C", repository, "show", f"{revision}:{path}"], check=True, capture_output=True).stdout


def attempt_trial(trial: Trial, attempt_name: str, author: Author, toolchain: Path, tree: Path, ticket: dict, guide: str, text: str) -> None:
    original, earlier = (tree / ticket["module"]).read_text(), None
    for attempt in range(1, ATTEMPTS + 1):
        call = f"{attempt_name}-{attempt}"
        started = time.monotonic()
        reply, used, made = author.ask(call, prompt(guide, ticket, text, tree, earlier))
        trial.author_seconds += time.monotonic() - started
        trial.input_tokens += used
        trial.output_tokens += made
        trial.attempts = attempt
        (author.out / "calls" / call / "reply.txt").write_text(reply)
        try:
            module = apply(original, reply)
        except ValueError as error:
            judged = Judged(Verdict.DOES_NOT_APPLY, f"It does not apply: {error}.")
        else:
            judged = judge(toolchain, tree, ticket, module, author.out / "calls" / call / "judge")
        trial.verdicts.append(judged.verdict + (" after repair" if judged.repaired else ""))
        trial.verdict = judged.verdict
        if judged.verdict in (Verdict.ACCEPTED, Verdict.HIDDEN_TEST):
            return
        earlier = (reply, judged.feedback)


def run_trial(trial: Trial, *arguments) -> Trial:
    """One trial. A trial lost to the provider or the runner runs once more."""
    started = time.monotonic()
    for turn in ("", "-again"):
        fresh = Trial(trial.ticket, trial.arm, trial.sample, lost=trial.lost)
        try:
            attempt_trial(fresh, f"{trial.ticket}-{trial.arm}{trial.sample}{turn}", *arguments)
            trial = fresh
            break
        except LostCall as error:
            trial.lost = f"{trial.lost}; {error}" if trial.lost else str(error)
    trial.seconds = time.monotonic() - started
    return trial


def guides(toolchain: Path, out: Path) -> dict[str, str]:
    for name in ("xsh", "xsht"):
        if sha256((toolchain / name).read_bytes()) != DIGESTS[name]:
            raise SystemExit(f"{toolchain / name} is not the registered build")
    control, lessons = out / "guide-B.md", out / "guide-C.md"
    command = ["docker", "run", "--rm", "--network", "none", "-v", f"{toolchain}/xsht:/usr/local/bin/xsht:ro", IMAGE, "xsht", "guide"]
    control.write_bytes(subprocess.run(command, check=True, capture_output=True).stdout)
    subprocess.run(["patch", "-s", "-o", lessons, control, LAB / "tasks/fleet-lessons.patch"], check=True)
    for arm, path in (("B", control), ("C", lessons)):
        if sha256(path.read_bytes()) != DIGESTS[arm]:
            raise SystemExit(f"{path} is not the registered guide")
    return {"B": control.read_text(), "C": lessons.read_text()}


def order(tickets: list[dict]) -> list[Trial]:
    """Every ticket in both arms, sample by sample; the arm that goes first alternates."""
    return [Trial(ticket["name"], arm, sample) for sample in (1, 2) for index, ticket in enumerate(tickets)
            for arm in (("B", "C") if (index + sample) % 2 else ("C", "B"))]


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("validate", "prompts", "run"), help="judge the shipped fixes and the originals; write the first prompts; ask the author")
    parser.add_argument("out", type=Path, help="private output directory; an interrupted run resumes in it")
    parser.add_argument("--toolchain", type=Path, required=True, help="directory with the registered Linux arm64 xsh and xsht")
    parser.add_argument("--repositories", type=Path, required=True, help="directory with the stuff, buildlib and laputa checkouts")
    parser.add_argument("--jobs", type=int, default=3)
    options = parser.parse_args()
    out, toolchain = options.out.resolve(), options.toolchain.resolve()
    out.mkdir(parents=True, exist_ok=True)
    tickets = json.loads((LAB / "tasks/fleet-tickets.json").read_text())
    written, guide = texts(), guides(toolchain, out)
    if list(written) != [ticket["name"] for ticket in tickets]:
        raise SystemExit("the ticket texts and the tickets differ")
    trees = {ticket["name"]: export(options.repositories, ticket, out) for ticket in tickets}

    if options.mode == "prompts":
        (out / "prompts").mkdir(exist_ok=True)
        for ticket in tickets:
            text = prompt(guide["B"], ticket, written[ticket["name"]], trees[ticket["name"]], None)
            (out / "prompts" / f"{ticket['name']}.md").write_text(text)
            print(ticket["name"], len(text.encode()))
        return

    if options.mode == "validate":
        def check(ticket: dict) -> bool:
            repository, tree = options.repositories / ticket["repository"].split("/")[1], trees[ticket["name"]]
            fixed = judge(toolchain, tree, ticket, shown(repository, ticket["fix"], ticket["module"]).decode(), out / "validate" / ticket["name"] / "fix")
            base = judge(toolchain, tree, ticket, (tree / ticket["module"]).read_text(), out / "validate" / ticket["name"] / "base")
            print(ticket["name"], fixed.verdict, base.verdict, fixed.feedback[:400], flush=True)
            return (fixed.verdict, base.verdict) == (Verdict.ACCEPTED, Verdict.HIDDEN_TEST)
        with ThreadPoolExecutor(options.jobs) as pool:
            good = sum(pool.map(check, tickets))
        print(f"{good} of {len(tickets)} tickets judge as registered")
        raise SystemExit(good != len(tickets))

    results, lock, author = out / "results.jsonl", threading.Lock(), Author(out)
    done = {(row["ticket"], row["arm"], row["sample"]) for row in map(json.loads, results.read_text().splitlines())} if results.exists() else set()
    by_name = {ticket["name"]: ticket for ticket in tickets}

    def work(trial: Trial) -> None:
        if (trial.ticket, trial.arm, trial.sample) in done:
            return
        name = trial.ticket
        try:
            finished = run_trial(trial, author, toolchain, trees[name], by_name[name], guide[trial.arm], written[name])
        except BudgetSpent:
            print(f"{name} {trial.arm}{trial.sample}: the call budget is spent", flush=True)
            return
        with lock, results.open("a") as stream:
            stream.write(json.dumps(asdict(finished)) + "\n")
        print(name, f"{trial.arm}{trial.sample}", finished.verdict or "lost", finished.verdicts, f"{finished.seconds:.0f}s", finished.lost or "", flush=True)

    with ThreadPoolExecutor(options.jobs) as pool:
        list(pool.map(work, order(tickets)))


if __name__ == "__main__":
    main()
