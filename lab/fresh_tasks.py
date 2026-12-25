"""Have GPT-6.2 Sol write fresh Code Mode tasks, and check each one with containers and with solvers that see only its prompt.

The author gets text and returns text. Everything it writes runs offline in the harness's containers, fixtures included.
The method and the acceptance rule are in lab/evidence/refresh/2026-12-25-moonshot.md.
"""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from enum import StrEnum
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys

import fleet_reader
import fleet_tickets as fleet

SPLIT = "pre5"
ROUNDS = 5
FILE = re.compile(r"^=== FILE (\S+) ===\n(.*?)^=== END ===[ \t]*$", re.S | re.M)
CODE = re.compile(r"^```(?:xsh|ts|typescript|mts)?\n(.*?)^```", re.S | re.M)
SYSTEM = "You write and solve small, exact programming tasks for a benchmark. Follow the requested output format and add nothing else."
FORMAT = """Reply with whole files only, each in this form:

=== FILE task.json ===
content
=== END ==="""

DRAFT = """Write one new benchmark task. A program of about 40 to 140 lines should solve it, in either XSH (a typed scripting language) or
TypeScript on Node.js. The same prompt goes to authors of both, so it must not favour one.

# Subject

Id: {id}. Track: {track}. {idea}

Choose the details so that they need care: ordering, a failure in the middle, malformed input, an empty case. Do not make it a puzzle.

# Files to write

- task.json: the same keys as the examples. "split" is "pre5", "origin" is "new (pre5 split)", "xsh_api" is []. "exit_codes" lists every status the
  public variant may end with, never 1 or 3. "ts_modules" names the Node.js modules a solution would import.
- fixture.py: setup(variant, work) and judge(variant, work, outcome), importing only the standard library and fixtures.
- reference.mts: a correct solution.
- wrong/NAME.mts: 5 whole programs, each correct except for one plausible mistake that breaks a stated rule. Each must type-check, end normally
  and be caught by the judge.

# Rules

- The description states every rule the judge applies, and the judge tests every rule the description states. A reader who does exactly what
  the text says passes every variant. Say what order results have, what is printed where, what each exit status means, what malformed input
  does, and that nothing else is printed or changed.
- 5 to 8 variants. The first is "public" and shows the ordinary case. The others cover one rule each.
- Compare JSON output after parsing it, and other output exactly. Strings sort by UTF-8 bytes. Check standard error only for being empty or not.
- Set no trap that only one of the two languages meets. In particular, every string that is sorted is ASCII in every variant, so that sorting by
  UTF-16 units gives the same order, and no wrong program differs only in that. Integers stay below 2^53. Keep to the inputs a real tool would meet.
- A usage error needs a stated exit status and leaves everything unchanged.
- Nothing may depend on the clock, on a random number, on timing finer than 200 ms or on the order a directory is listed in.
- All files are under /work. The program runs as an ordinary user. Fixture commands may only use /bin/sh.
- The files cross a file share: use no setuid, setgid or sticky bits, no device files, no names that differ only in case, and no unreadable files.
- {track_rule}
- The judge computes what it expects from the variant's data with its own code, and gives a short reason for every wrong result.
- Do not reuse a subject from this list: {used}

# The fixture library, fixtures.py

{fixtures}

# The fixture service, for shared tasks

{service}

# Two finished tasks as examples of form, not of content

{examples}

{format}
"""
TRACK_RULES = {
    "native": "The task is native: no capabilities and no types in task.json, and setup returns no responses.",
    "shared": ("The task is shared: it has 2 to 5 capabilities with types, and setup returns the responses for every call a correct program can "
               "make. A failed result is {\"error\": {\"kind\": KIND, \"message\": TEXT, \"performed\": BOOL}}. The description names each call as in the examples."),
}
REVISE = """This benchmark task is finished except for one correction:

{correction}

Change nothing else about what the task asks. Send only the files that change, each one whole. If nothing needs to change, send task.json as it is.
To delete a wrong program, send it with nothing between its two lines.

{format}

# The files now

{files}
"""
FAILED = """The harness found these problems:

{problem}

Correct them. Send only the files that change, each one whole.

{format}"""
SOLVE_XSH = """{guide}

Negate with `!x`, never `not x`.

# Library reference

{api}

{prompt}"""
RETRY = """The program does not pass:

{problem}

Reply with the whole corrected program in one code block."""
REVIEW = """Below are the prompt of a benchmark task and its judge. A program is judged only by the judge, and its author sees only the prompt.
Find real defects of these kinds:

- unstated: a correct reading of the prompt can fail the judge
- untested: the prompt states a rule that no variant would catch a program breaking
- ambiguous: a sentence has two readings and the judge accepts only one

Report at most the 6 that a real solution is most likely to meet, not tricks that only a hostile program would play. Ignore style and rules that
the prompt settles somewhere else. Reply with one JSON array of objects with "kind" and "detail" and nothing else.
Reply [] when there is no defect.

# Prompt

{description}

# Declarations the author also sees

{declared}

# Judge, fixture.py

{fixture}
"""
REVIEWED = """An independent reader compared the description with the judge and reports:

{findings}

Some reports may be mistaken. Correct every real one, in the description or in the fixture, and keep the task about as long as it is. Send
only the files that change, each one whole. If none is real, send task.json unchanged.

{format}"""
SELECTORS = """This XSH program is a correct solution of a task:

{program}

List the library entries it uses, as selectors for xsht api: "api:MODULE.NAME" for a module function, "method:TYPE.NAME" for a method and
"language:TOPIC.NAME" for a language entry. Take them only from this list:

{names}

Reply with one JSON array of 4 to 14 strings and nothing else."""


class Track(StrEnum):
    NATIVE = "native"
    SHARED = "shared"


class Arm(StrEnum):
    XSH = "xsh"
    TS = "ts"


SUFFIX = {Arm.XSH: ".xsh", Arm.TS: ".mts"}


@dataclass(frozen=True)
class Seed:
    id: str
    track: Track
    idea: str


@dataclass(frozen=True)
class Bench:
    """A checkout's bench/codemode, the tools it runs and the scratch directory for its copies."""
    source: Path
    xsh: Path
    xsht: Path
    toolchain: Path
    out: Path

    def run(self, seed: Seed, *command: str) -> subprocess.CompletedProcess[str]:
        """Run one harness command on this task alone, in a copy of the bench with its own records."""
        copy = self.out / "copies" / seed.id
        shutil.rmtree(copy, ignore_errors=True)
        bench = copy / "bench/codemode"
        bench.mkdir(parents=True)
        for name in ("harness", "harness_xsh", "contexts"):
            shutil.copytree(self.source / name, bench / name, ignore=shutil.ignore_patterns("golden", "judge-golden", "tests"))
        shutil.copy2(self.source / "codemode", bench / "codemode")
        shutil.copytree(self.task(seed), bench / "tasks" / SPLIT / seed.id)
        environment = os.environ | dict(CODEMODE_XSH=str(self.xsh), CODEMODE_RUNS=str(copy / "runs"), CODEMODE_TOOLCHAIN=str(self.toolchain))
        return subprocess.run([bench / "codemode", *command, "--split", SPLIT, "--task", seed.id], capture_output=True, text=True, env=environment, timeout=1800)

    def task(self, seed: Seed) -> Path:
        return self.out / "tasks" / seed.id

    def reference(self, seed: Seed, arm: Arm) -> str | None:
        """What is wrong with the task's reference in one language, or None."""
        ran = self.run(seed, "references", "--arm", arm)
        if ran.returncode == 0:
            return None
        problem = (ran.stdout + ran.stderr).strip()
        programs = sorted((self.out / "copies" / seed.id / "runs").glob("qualification/*/*/reference-xsh/program/main.xsh"))
        if arm is Arm.XSH and programs:
            checked = subprocess.run([self.xsht, "check", programs[0]], capture_output=True, text=True)
            if checked.returncode:
                problem = checked.stdout + checked.stderr
        return problem[:6000]

    def wrong(self, seed: Seed) -> str | None:
        """The wrong programs that the judge did not reject as wrong, or None."""
        ran = self.run(seed, "judges")
        if ran.returncode == 0:
            return None
        missed = [line for line in ran.stdout.splitlines() if "NOT REJECTED" in line or "no wrong programs" in line]
        return ("Wrong programs must type-check, end normally and get a wrong verdict.\n" + ("\n".join(missed) or ran.stdout + ran.stderr))[:6000]


def files(answer: str) -> dict[str, str]:
    return {name: body for name, body in FILE.findall(answer)
            if name in ("task.json", "fixture.py", "reference.mts") or re.fullmatch(r"wrong/[a-z0-9-]+\.mts", name)}


def code(answer: str) -> str:
    found = CODE.search(answer)
    return found.group(1) if found else answer


def malformed(seed: Seed, folder: Path, selected: list[str]) -> str | None:
    """What is wrong with the shape of the task's files, or None."""
    for name in ("task.json", "fixture.py", "reference.mts"):
        if not (folder / name).exists():
            return f"{name} is missing"
    try:
        task = json.loads((folder / "task.json").read_text())
    except ValueError as error:
        return f"task.json is not JSON: {error}"
    if not isinstance(task, dict):
        return "task.json is not a JSON object"
    wanted = dict(id=seed.id, split=SPLIT, track=seed.track.value, xsh_api=selected)
    wrong = [f"{name} is {task.get(name)!r}, not {value!r}" for name, value in wanted.items() if task.get(name) != value]
    if not 5 <= len(task.get("variants", [])) <= 9 or task["variants"][0] != "public":
        wrong.append("variants must be 5 to 8 names, public first")
    if len(list((folder / "wrong").glob("*.mts"))) < 4:
        wrong.append("at least 4 wrong programs are needed")
    return "\n".join(wrong) or None


class Budget:
    def __init__(self, out: Path, dollars: float):
        self.author, self.dollars = fleet.Sol(out, SYSTEM, limit=1000), dollars

    def ask(self, name: str, prompt: str, session: str | None = None) -> str:
        used = fleet_reader.spent(self.author.out / "calls")
        if used > self.dollars:
            raise SystemExit(f"stopped before {name}: {used:.2f} of {self.dollars:.2f} dollars used")
        return self.author.ask(name, prompt, session=session)[0]


def save(folder: Path, found: dict[str, str]) -> None:
    for name, body in found.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if name.startswith("wrong/") and not body.strip():
            path.unlink(missing_ok=True)
        else:
            path.write_text(body)


def settle(bench: Bench, budget: Budget, seed: Seed, prompt: str, stage: str, selected: list[str] | None = None) -> None:
    """Ask in the task's session until the reference passes and every wrong program is caught."""
    folder = bench.task(seed)
    for number in range(1, ROUNDS + 1):
        save(folder, files(budget.ask(f"{seed.id}-{stage}-{number}", prompt, session=seed.id)))
        problem = malformed(seed, folder, selected or []) or bench.reference(seed, Arm.TS) or bench.wrong(seed)
        print(f"{seed.id} {stage} {number}: {'settled' if problem is None else problem[:160]!r}", file=sys.stderr, flush=True)
        if problem is None:
            return
        prompt = FAILED.format(problem=problem, format=FORMAT)
    raise RuntimeError(f"{stage} did not settle in {ROUNDS} rounds")


def solve(bench: Bench, budget: Budget, seed: Seed, arm: Arm, materials: dict[str, str], stage: str) -> list[str]:
    """Solve from the prompt alone, write the passing program to blind/, and return why each earlier one failed."""
    condition = "xsh-selected" if arm is Arm.XSH else "ts"
    shown = bench.run(seed, "prompt", "--condition", condition)
    shown.check_returncode()
    prompt = shown.stdout
    if arm is Arm.XSH:
        prompt = SOLVE_XSH.format(guide=materials["guide"], api=materials["api"], prompt=prompt[prompt.index("## Your task"):])
    folder, target = bench.task(seed), "reference" + SUFFIX[arm]
    kept = (folder / target).read_text() if (folder / target).exists() else None
    problems: list[str] = []
    try:
        for number in range(1, ROUNDS + 1):
            program = code(budget.ask(f"{seed.id}-{stage}-{arm}-{number}", prompt, session=f"{seed.id}-{stage}-{arm}"))
            (folder / target).write_text(program)
            problem = bench.reference(seed, arm)
            print(f"{seed.id} {stage} {arm} {number}: {'passes' if problem is None else problem[:160]!r}", file=sys.stderr, flush=True)
            if problem is None:
                (folder / "blind").mkdir(exist_ok=True)
                (folder / "blind" / target).write_text(program)
                return problems
            problems.append(problem)
            prompt = RETRY.format(problem=problem)
        raise RuntimeError(f"no blind {arm} program passes after {ROUNDS} programs: {problems[-1][:300]}")
    finally:
        if arm is Arm.TS and kept is not None:
            (folder / target).write_text(kept)


def selectors(bench: Bench, budget: Budget, seed: Seed, names: str) -> list[str]:
    program = (bench.task(seed) / "reference.xsh").read_text()
    prompt = SELECTORS.format(program=program, names=names)
    for number in (1, 2, 3):
        answer = budget.ask(f"{seed.id}-api-{number}", prompt)
        chosen = json.loads(answer[answer.index("["):answer.rindex("]") + 1])
        ran = subprocess.run([bench.xsht, "api", "--strict", *chosen], capture_output=True, text=True)
        if ran.returncode == 0:
            return chosen
        prompt += f"\n\nThe list {json.dumps(chosen)} was refused: {ran.stderr[:800]}"
    raise RuntimeError("no list of selectors resolves")


def make(bench: Bench, budget: Budget, seed: Seed, materials: dict[str, str]) -> dict:
    folder = bench.task(seed)
    shutil.rmtree(folder, ignore_errors=True)
    draft = DRAFT.format(id=seed.id, track=seed.track, idea=seed.idea, track_rule=TRACK_RULES[seed.track], used=materials["used"],
                         fixtures=materials["fixtures"], service=materials["service"], examples=materials["examples"], format=FORMAT)
    settle(bench, budget, seed, draft, "draft")
    description = json.loads((folder / "task.json").read_text())
    declared = json.dumps({name: description.get(name) for name in ("types", "capabilities")})
    answer = budget.ask(f"{seed.id}-review", REVIEW.format(description=description["description"], declared=declared, fixture=(folder / "fixture.py").read_text()))
    findings = json.loads(answer[answer.index("["):answer.rindex("]") + 1])
    if findings:
        settle(bench, budget, seed, REVIEWED.format(findings=json.dumps(findings, indent=1), format=FORMAT), "reviewed")
    misses = {arm.value: solve(bench, budget, seed, arm, materials, "blind") for arm in (Arm.TS, Arm.XSH)}
    task = json.loads((folder / "task.json").read_text())
    task["xsh_api"] = selectors(bench, budget, seed, materials["names"])
    (folder / "task.json").write_text(json.dumps(task, indent=2, ensure_ascii=False) + "\n")
    return dict(id=seed.id, findings=findings, misses=misses)


def revise(bench: Bench, budget: Budget, seed: Seed, correction: str) -> None:
    """Correct a finished task in a new session, then require both blind solutions to pass as they are. A failure restores the task, and so
    does the next revision after an interrupted one."""
    folder, before = bench.task(seed), bench.out / "before-revision" / seed.id
    if before.exists():
        shutil.rmtree(folder)
        shutil.copytree(before, folder)
    else:
        shutil.copytree(folder, before)
    try:
        correct(bench, budget, seed, correction)
    except BaseException:
        shutil.rmtree(folder)
        before.replace(folder)
        raise
    shutil.rmtree(before)


def correct(bench: Bench, budget: Budget, seed: Seed, correction: str) -> None:
    folder = bench.task(seed)
    shown = [f"=== FILE {path.relative_to(folder)} ===\n{path.read_text()}=== END ===" for path in
             (folder / "task.json", folder / "fixture.py", folder / "reference.mts", *sorted((folder / "wrong").glob("*.mts")))]
    selected = json.loads((folder / "task.json").read_text())["xsh_api"]
    settle(bench, budget, seed, REVISE.format(correction=correction, format=FORMAT, files="\n\n".join(shown)), "revised", selected)
    kept = (folder / "reference.mts").read_text()
    (folder / "reference.mts").write_text((folder / "blind/reference.mts").read_text())
    try:
        problem = bench.reference(seed, Arm.TS)
    finally:
        (folder / "reference.mts").write_text(kept)
    problem = problem or bench.reference(seed, Arm.XSH)
    if problem:
        raise RuntimeError(f"a blind solution no longer passes: {problem[:400]}")


def text(*command: object) -> str:
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def gather(bench: Bench, examples: list[str]) -> dict[str, str]:
    """The texts every prompt shares. Task ids of the sealed split are left out, and its files are never opened."""
    tasks = bench.source / "tasks"
    used = sorted(path.name.split("-", 1)[1] for split in ("dev", "pre", "pre2", "pre3", "pre4") for path in (tasks / split).iterdir() if path.is_dir())
    shown = []
    for example in examples:
        folder = tasks / "pre4" / example
        shown += [f"=== FILE {example}/{name} ===\n{(folder / name).read_text()}=== END ===" for name in ("task.json", "fixture.py", "reference.mts")]
    summary = text(bench.xsht, "api", "summary")
    return dict(
        used=", ".join(used), fixtures=(bench.source / "harness/fixtures.py").read_text(), service=(bench.source / "harness/service.mjs").read_text(),
        examples="\n\n".join(shown), guide=text(bench.xsht, "guide"), names=summary,
        api="".join(text(bench.xsht, "api", "--details", "basic", query) for query in (
            "method:Str", "method:List", "method:Map", "method:Path", "method:Bytes", "method:Regex", "method:Digest", "language:stream",
            "module:fs", "module:json", "module:process", "module:time", "module:bytes", "module:hash", "module:path", "module:io", "module:env", "language:core")))


def main() -> None:
    parser = ArgumentParser(description=__doc__, epilog=(
        "Example: fresh_tasks.py seeds.json --bench XSH/bench/codemode --xsh XSH --xsht XSHT --toolchain DIR --out .work/tmp/pre5/run --dollars 20. "
        "A rerun skips tasks that have a result and pays again for the others. Ctrl-C stops the run and keeps finished calls (SIGINT, shell 130)."))
    parser.add_argument("seeds", type=Path, help="JSON array of {id, track, idea}")
    parser.add_argument("--bench", type=Path, required=True, help="bench/codemode of an XSH checkout that contains fixtures of this split")
    parser.add_argument("--xsh", type=Path, required=True, help="host xsh that runs the harness")
    parser.add_argument("--xsht", type=Path, required=True, help="host xsht of the pinned release, for the guide and the library reference")
    parser.add_argument("--toolchain", type=Path, required=True, help="directory with the pinned Linux xsh and xsht")
    parser.add_argument("--out", type=Path, required=True, help="keeps every call, task and result")
    parser.add_argument("--dollars", type=float, required=True, help="no call starts once this much is spent at list prices")
    parser.add_argument("--jobs", type=int, default=4, help="tasks at once (default: 4)")
    parser.add_argument("--only", action="append", default=[], help="task id; may be repeated")
    parser.add_argument("--revise", type=Path, help="file with one correction to make in finished tasks; needs --only")
    options = parser.parse_args()
    if options.revise and not options.only:
        parser.error("--revise needs --only")
    bench = Bench(options.bench.resolve(), options.xsh.resolve(), options.xsht.resolve(), options.toolchain.resolve(), options.out.resolve())
    seeds = [Seed(row["id"], Track(row["track"]), row["idea"]) for row in json.loads(options.seeds.read_text())]
    unknown = set(options.only) - {seed.id for seed in seeds}
    if unknown:
        parser.error(f"--only names no seed: {', '.join(sorted(unknown))}")
    budget = Budget(bench.out, options.dollars)
    shared = {track: gather(bench, examples) for track, examples in (
        (Track.NATIVE, ["pre4-lock-update", "pre4-proc-summary"]), (Track.SHARED, ["pre4-key-rotate", "pre4-incident-timeline"]))}
    results = bench.out / "results"
    results.mkdir(exist_ok=True)

    def one(seed: Seed) -> bool:
        path = results / f"{seed.id}.json"
        if path.exists() and not options.revise:
            return True
        try:
            if options.revise:
                revise(bench, budget, seed, options.revise.read_text())
                return True
            partial = path.with_suffix(".partial")
            partial.write_text(json.dumps(make(bench, budget, seed, shared[seed.track]), indent=1))
            partial.replace(path)
            return True
        except (RuntimeError, ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, fleet.LostCall) as error:
            print(f"{seed.id} stopped: {type(error).__name__}: {str(error)[:400]}", file=sys.stderr, flush=True)
            return False

    wanted = [seed for seed in seeds if not options.only or seed.id in options.only]
    with ThreadPoolExecutor(options.jobs) as pool:
        try:
            done = list(pool.map(one, wanted))
        except KeyboardInterrupt:
            pool.shutdown(wait=False, cancel_futures=True)
            print("interrupted: finished tasks are kept, and the same command goes on with the others", file=sys.stderr)
            signal.signal(signal.SIGINT, signal.SIG_DFL)
            signal.raise_signal(signal.SIGINT)
    print(f"{sum(done)} of {len(wanted)} tasks finished, {fleet_reader.spent(bench.out / 'calls'):.2f} dollars used")
    raise SystemExit(0 if all(done) else 1)


if __name__ == "__main__":
    main()
