"""Run a manual local FX development queue, one disposable Buildlib guest per ticket."""

import argparse
import asyncio
from collections.abc import AsyncIterator, Callable, Coroutine, Iterator
from contextlib import aclosing, asynccontextmanager, closing, contextmanager
from dataclasses import asdict, dataclass
from enum import StrEnum
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time

import gate
import guest_inference as inference
import neutrino
import omlx_build
from xsh_cli import LOCK_TASKS, PAIRS, PAIR_STEMS, Task, prepare_cli, submission
from xsh_history import CAUSES_FILE, IMAGE_FILE, JSON_FILE, LOCK_TEXT_FILE, SETTLE_FILE, TARGETS_FILE, lock_imports
from xsh_port import (
    BINDING_TRACKS, DOC_RULE, LINT_TRACKS, PACKAGES, PAIRED, TRACKS, WITH_IMPORTS, grade, selected_track, verify_track,
)

BUILD = "5a4b22628d5b209bab020c29ee951bf2add16c44"
SPLASH_SHA256 = "67166819ab453bf2ffa222d77ff50bfbe1e08e7b7c54a100a3606fe1c158df94"
REPORT = Path(__file__).resolve().with_name("xsh") / "queue_report.xsh"
MODULES = {Task.SETTLE: SETTLE_FILE, Task.CAUSES: CAUSES_FILE, Task.JSON: JSON_FILE,
           Task.QUOTED: TARGETS_FILE, Task.NUMBERS: LOCK_TEXT_FILE}
IMPORTS = {Task.CAUSES: SETTLE_FILE, Task.JSON: IMAGE_FILE, Task.NUMBERS: TARGETS_FILE}
SAMPLE_SECONDS = 1.0


class ToolUse(StrEnum):
    CHECK = "check"
    DISCOVER = "discover"
    LINT = "lint"


def focus(tools: ToolUse, parent: bytes | None = None, dependency: tuple[str, bytes] | None = None) -> str:
    if tools is ToolUse.DISCOVER:
        policy = ("Use shell only for xsht api and xsht check solution.xsh. "
                  "Look up unfamiliar contracts and defaults with xsht api before writing. ")
    elif tools is ToolUse.LINT:
        policy = f"Use shell only for {inference.LINT_COMMAND}. "
    else:
        policy = "Use shell only for xsht check solution.xsh. "
    if parent is None:
        start = "Write /work/solution.xsh with write_file. "
    else:
        copy = f"tail -c {len(parent)} task.md > solution.xsh"
        if dependency is not None:
            name, data = dependency
            copy = f"tail -c {len(data) + len(parent)} task.md | head -c {len(data)} > {name} && " + copy
        start = (f"First run `{copy}` once in shell to copy the module below. "
                 "Then use read_file and edit_file on /work/solution.xsh. For the rest of the task, "
                 "follow these rules. ")
    return (start + policy
            + "Once it checks, stop with a short answer. No delegation or other files. You have twelve requests. ")


class Aid(StrEnum):
    NONE = "none"
    PATH = "path"
    MKDIR = "mkdir"
    BOTH = "both"
    MODULE = "module"


class Outcome(StrEnum):
    SUBMITTED = "submitted"
    FAILED = "agent_failed"
    NO_ARTIFACT = "no_artifact"
    TIMEOUT = "timeout"
    CALL_LIMIT = "call_limit"


@dataclass(frozen=True)
class Edit:
    observed_s: float
    sha256: str
    accepted: bool
    final: bool


@dataclass(frozen=True)
class Result:
    task: Task
    cases: int
    outcome: Outcome
    accepted: bool
    edits: list[Edit]
    first_observed_pass: bool | None
    first_correct_s: float | None
    prompt_sha256: str
    agent_s: float
    total_s: float
    calls: list[inference.Call]
    proposal_sha256: str | None

    def record(self) -> dict:
        data = asdict(self)
        for call in data["calls"]:
            del call["snapshot"]
        return data


def hints(xsh: Path, aid: Aid) -> str:
    if aid is Aid.NONE:
        return ""
    if aid is Aid.MODULE:
        return "\nUse `export proc` for a procedure called by another module. A bare `proc` is private." + DOC_RULE
    guide = (xsh / "docs/python-porting-guide.md").read_text().splitlines()
    rows = []
    for kind, prefix in [(Aid.PATH, "Path(sys.argv[1])"), (Aid.MKDIR, "path.mkdir(parents=True, exist_ok=True)")]:
        if aid in (kind, Aid.BOTH):
            [row] = [line for line in guide if line.startswith(f"| `{prefix}` |")]
            rows.append(row)
    return "\nPorting guide\n" + "\n".join(rows)


def save(path: Path, result: dict) -> None:
    partial = path.with_suffix(".tmp")
    try:
        partial.write_text(json.dumps(result, indent=2) + "\n")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)


def payload(stage: Path, prompt: str, model: inference.Model) -> None:
    home = stage / "payload/home/probe/.fx"
    home.mkdir(parents=True)
    (home / "settings.json").write_text(json.dumps(inference.settings(model)))
    work = stage / "payload/work"
    work.mkdir()
    (work / "task.md").write_text(prompt)


def console(stage: Path) -> bytes:
    with (stage / "console.log").open("rb") as log:
        data = log.read(262145)
    if len(data) > 262144 or b"GUEST-READY" not in data.splitlines():
        raise ValueError("invalid guest preflight or capture")
    return data


def scripted_reply(index: int, action: tuple[str, dict] | None, model: inference.Model) -> Iterator[bytes]:
    delta: dict = {"role": "assistant"}
    if action is None:
        delta["content"] = "done"
    else:
        tool, arguments = action
        delta["tool_calls"] = [dict(index=0, id=f"call_{index}", type="function",
                                    function=dict(name=tool, arguments=json.dumps(arguments)))]
    for part, finish in [(delta, None), ({}, "stop" if action is None else "tool_calls")]:
        event = dict(id="fixture", object="chat.completion.chunk", model=model.name,
                     choices=[dict(index=0, delta=part, finish_reason=finish)])
        yield b"data: " + json.dumps(event).encode() + b"\n"


async def fixture(stage: Path, kit: Path, host: Path, model: inference.Model, lane: int = 1) -> None:
    prompt = f"Run the scripted checks for guest {lane}."
    payload(stage, prompt, model)
    calls: list[inference.Call] = []
    track = selected_track()
    candidate = track in LINT_TRACKS
    output = 41 + lane
    program = f"print {output}\n"
    if candidate:
        capture = "let result = try { failing() }\nmatch result" if track in BINDING_TRACKS else "match try { failing() }"
        program = ('proc failing() -> Result[Int] { Err(error.failure("bad")) }\n'
                   + capture + f" {{\n  Ok(_) => print {output}\n  Err(_) => print 0\n}}\n")

    async def scripted(body: bytes, call: inference.Call) -> AsyncIterator[bytes]:
        messages = json.loads(body)["messages"]
        index = len(calls)
        if index == 1:
            if messages[-1]["content"] != prompt:
                raise ValueError("unexpected scripted guest prompt")
            action = "shell", dict(action="run", command="xsht api --strict method:Path.rename")
        elif index == 2:
            result = json.loads(messages[-1]["content"])
            if (call.shells != (inference.Shell(inference.Command.API, 0),)
                    or "Path.rename(to: Path, overwrite: Bool" not in result["output_delta"]
                    or candidate != ("overwrite option defaults to false" in result["output_delta"])):
                raise ValueError("guest did not return the expected API")
            action = "write_file", dict(path="solution.xsh", content=program)
        elif index == 3:
            command = inference.LINT_COMMAND if candidate else "xsht check solution.xsh"
            action = "shell", dict(action="run", command=command)
        elif index == 4:
            expected = (inference.Shell(inference.Command.LINT, 0, True) if candidate
                        else inference.Shell(inference.Command.SOLUTION, 0))
            if call.shells != (expected,):
                raise ValueError(f"unexpected guest diagnostics: {call.shells}")
            action = "shell", dict(action="run", command="xsh solution.xsh")
        elif index == 5:
            result = json.loads(messages[-1]["content"])
            if (call.shells != (inference.Shell(inference.Command.OTHER, 0),)
                    or str(output) not in result["output_delta"].splitlines()):
                raise ValueError("guest shell failed to run the checked program")
            action = None
        else:
            raise ValueError("unexpected extra fixture request")
        for event in scripted_reply(index, action, model):
            yield event

    status = await inference.guest(kit, host, stage, calls, inference.Author(model, scripted))
    source = program.encode()
    if (status or [call.snapshot for call in calls] != [None, None, source, source, source]
            or submission(io.BytesIO(console(stage))) != source):
        raise ValueError("scripted guest failed")


def attest(process: asyncio.subprocess.Process) -> None:
    if (process.returncode is not None
            or omlx_build.live_attestation(str(process.pid), port=inference.HOST_PORT) != ("0.8.8", BUILD)):
        raise RuntimeError("lost the dedicated oMLX listener")


def loaded(model: inference.Model) -> bool:
    with closing(http.client.HTTPConnection("127.0.0.1", inference.HOST_PORT, timeout=3)) as conn:
        conn.request("GET", "/v1/models/status")
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"model status returned HTTP {response.status}")
        rows = json.loads(response.read(1048576))["models"]
        [row] = [row for row in rows if row["id"] == model.name]
        if row["loaded"] is not True or row["is_loading"]:
            return False
        if row["external_engine"] != model.external_engine or row["max_context_window"] != model.context:
            raise RuntimeError("unexpected oMLX engine or context")
        return True


def verify_models(models: Path, model: inference.Model) -> None:
    for name, revision in model.pins.items():
        omlx_build.verify_model(models / name, revision)


async def prepare_splash(state: Path, archive: Path, lanes: int = 1) -> None:
    if not archive.is_file():
        raise ValueError("--int4 requires a local Splash archive")
    with archive.open("rb") as data:
        if hashlib.file_digest(data, "sha256").hexdigest() != SPLASH_SHA256:
            raise ValueError("expected the pinned arm64 macOS 26 Splash 1.9.1 archive")
        data.seek(0)
        async with inference.child("/usr/bin/tar", "-xzf", "-", stdin=data, cwd=state) as extractor:
            if await asyncio.wait_for(extractor.wait(), 90):
                raise RuntimeError("cannot unpack the pinned Splash archive")
    launcher = state / "splash-launcher"
    launcher.write_text('''#!/bin/sh
set -eu
root=$(dirname "$0")/splash-1.9.1-arm64-macos26
exec "$root/python/bin/python3" -B -s -u "$root/install/launcher.py" "$@"
''')
    launcher.chmod(0o700)
    save(state / "settings.json", dict(logging=dict(log_dir=str(state.parent / "logs")), integrations=dict(
        splash_path=str(launcher), splash_kv_format="int8", splash_activations="auto",
        splash_max_memory_gb=28, splash_ane_prefill=False, splash_ssd_cache_gb=0,
        splash_max_concurrent_requests=lanes)))


def model_settings(models: Path, model: inference.Model) -> dict:
    config = dict(is_pinned=True, is_default=True, trust_remote_code=False,
                  max_context_window=model.context, max_tokens=16384, temperature=1.0, top_p=0.95, top_k=20,
                  dflash_enabled=model.draft is not None, mtp_enabled=False,
                  qwen35_ane_prefill_enabled=False, skip_vision_encoder=True)
    if model.draft:
        config["dflash_draft_model"] = str(models / model.draft.name)
    if model.external_engine:
        config["external_engine"] = model.external_engine
    return config


def memory_sample() -> tuple[int, int]:
    pressure = subprocess.check_output(["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"],
                                       text=True, timeout=10).strip()
    stats = subprocess.check_output(["/usr/bin/vm_stat"], text=True, timeout=10)
    pages = re.findall(r"^Swapouts:[ \t]+([0-9]+)\.?[ \t]*$", stats, re.MULTILINE)
    if not pressure.isdecimal() or len(pages) != 1:
        raise RuntimeError("cannot determine host pressure and swapouts")
    return int(pressure), int(pages[0])


async def monitor_memory(root: Path, ready: asyncio.Event) -> None:
    started = time.monotonic()
    previous = None
    increases = 0
    with (root / "pressure.jsonl").open("x") as log:
        while True:
            level, pages = await asyncio.to_thread(memory_sample)
            print(json.dumps(dict(t=time.monotonic() - started, pressure=level, swapouts=pages)), file=log, flush=True)
            if level != 1:
                raise RuntimeError(f"host memory pressure level {level}, stopping guest inference")
            if previous is not None:
                if pages < previous:
                    raise RuntimeError("host swapout counter went backwards")
                increases = increases + 1 if pages > previous else 0
                if increases >= 4:
                    raise RuntimeError("host swapouts rose in four consecutive intervals, stopping guest inference")
            previous = pages
            ready.set()
            await asyncio.sleep(SAMPLE_SECONDS)


@asynccontextmanager
async def supervised() -> AsyncIterator[asyncio.TaskGroup]:
    try:
        async with asyncio.TaskGroup() as group:
            yield group
    except ExceptionGroup as failures:
        if len(failures.exceptions) == 1:
            raise failures.exceptions[0] from None
        raise RuntimeError(", ".join(str(error) for error in failures.exceptions)) from failures


@asynccontextmanager
async def memory_guard(root: Path) -> AsyncIterator[None]:
    ready = asyncio.Event()
    async with supervised() as group:
        monitor = group.create_task(monitor_memory(root, ready))
        try:
            await ready.wait()
            yield
        finally:
            monitor.cancel()


@asynccontextmanager
async def serving_neutrino(root: Path, model: inference.Model) -> AsyncIterator[inference.Author]:
    port = inference.HOST_PORT
    if neutrino.owned(port) is not None:
        raise RuntimeError(f"a Neutrino-2 server already uses port {port}")
    header = root / "neutrino-key"
    with os.fdopen(os.open(header, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
        file.write("Authorization: Bearer " + (neutrino.HOME / "api-key").read_text().strip())

    async def author(body: bytes, call: inference.Call) -> AsyncIterator[bytes]:
        if await asyncio.to_thread(neutrino.owned, port) is None:
            raise RuntimeError("lost the dedicated Neutrino-2 listener")
        async with aclosing(inference.completion(body, call, model, (f"@{header}",))) as stream:
            async for event in stream:
                yield event

    try:
        async with memory_guard(root):
            health = await asyncio.to_thread(neutrino.serve, port, str(model.context))
            save(root / "engine.json", health)
            yield inference.Author(model, author)
    finally:
        header.unlink()
        await asyncio.to_thread(neutrino.stop, port)


@asynccontextmanager
async def serving(root: Path, model: inference.Model, archive: Path | None,
                  lanes: int = 1) -> AsyncIterator[inference.Author]:
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind(("127.0.0.1", inference.HOST_PORT))
    home = Path.home() / ".omlx"
    if (home / "serve.pid").exists():
        raise RuntimeError("daily oMLX has a PID file. Check make status and stop the idle server before evaluation")
    build = home / "builds" / BUILD
    omlx_build.verify(build, BUILD, "0.8.8")
    models = home / ("r8-models" if archive is not None else "models")
    verify_models(models, model)
    with tempfile.TemporaryDirectory(dir=root) as tmp, (root / "serve.log").open("xb") as log:
        state = Path(tmp)
        directory = state / "models"
        directory.mkdir()
        (directory / model.name).symlink_to(models / model.name, target_is_directory=True)
        env = dict(PATH="/usr/bin:/bin:/usr/sbin:/sbin", HOME=tmp, TMPDIR=tmp,
                   XDG_CACHE_HOME=str(state / "xdg"), HF_HOME=str(state / "hf"),
                   TRANSFORMERS_OFFLINE="1", HF_HUB_OFFLINE="1", PYTHONNOUSERSITE="1")
        if archive is not None:
            await prepare_splash(state, archive, lanes)
            env["SPLASH_DATA_DIR"] = str(state / "splash-data")
        save(state / "model_settings.json", dict(version=3, models={model.name: model_settings(models, model)}))
        command = [build / "bin/omlx", "serve", "--base-path", state, "--model-dir", directory,
                   "--host", "127.0.0.1", "--port", str(inference.HOST_PORT), "--memory-guard-gb", "48",
                   "--max-concurrent-requests", str(lanes), "--hot-cache-max-size", "4GB",
                   "--paged-ssd-cache-dir", state / "cache", "--paged-ssd-cache-max-size", "4GB",
                   "--headless", "--no-hf-cache"]
        async with (memory_guard(root),
                    inference.child(*command, stdin=asyncio.subprocess.DEVNULL, stdout=log,
                                    stderr=log, cwd=state, env=env, shutdown=30) as process):
            async def author(body: bytes, call: inference.Call) -> AsyncIterator[bytes]:
                await asyncio.to_thread(attest, process)
                if not await asyncio.to_thread(loaded, model):
                    raise RuntimeError("lost the selected oMLX model")
                async with aclosing(inference.completion(body, call, model)) as stream:
                    async for event in stream:
                        yield event

            deadline = time.monotonic() + 90
            while time.monotonic() < deadline:
                if process.returncode is not None:
                    raise RuntimeError("dedicated server stopped during startup")
                try:
                    await asyncio.to_thread(attest, process)
                except (ValueError, subprocess.CalledProcessError):
                    await asyncio.sleep(1)
                    continue
                if await asyncio.to_thread(loaded, model):
                    yield inference.Author(model, author)
                    await asyncio.to_thread(attest, process)
                    return
                await asyncio.sleep(1)
            raise TimeoutError("unable to attest dedicated oMLX server")


def judge(driver: Path, stage: Path, expected: list[object], source: bytes) -> bool:
    if not source or b"\0" in source:
        return False
    try:
        source.decode("utf-8")
    except UnicodeDecodeError:
        return False
    with (stage / "solution.xsh").open("xb") as output:
        output.write(source)
    subprocess.run([driver, "module", stage], check=True, start_new_session=True)
    return grade(stage, expected)


async def revisions(driver: Path, stage: Path, expected: list[object], calls: list[inference.Call],
                    final: bytes | None, elapsed: float, parent: bytes | None = None) -> list[Edit]:
    seen: set[str] = set()
    observations: list[Edit] = []
    snapshots = [(call.started, call.snapshot) for call in calls if call.snapshot != parent]
    for seconds, code in snapshots + [(elapsed, final)]:
        if code is None:
            continue
        digest = hashlib.sha256(code).hexdigest()
        if digest in seen:
            continue
        if code == final:
            target = stage
        else:
            target = stage / f"edit-{len(seen) + 1}" / stage.name
            target.mkdir(parents=True)
            for name in ("input.json", "main.xsh"):
                (target / name).write_bytes((stage / name).read_bytes())
        accepted = await asyncio.to_thread(judge, driver, target, expected, code)
        seen.add(digest)
        observations.append(Edit(seconds, digest, accepted, code == final))
    return observations


def pair_files(task: Task, source: bytes) -> dict[str, bytes]:
    first, second = (text.encode() for text in json.loads(source))
    if inference.pair_source(first, second) != source:
        raise ValueError("expected a canonical pair of sources")
    return dict(zip(PAIRS[task], (first, second), strict=True))


def proposal(stage: Path, source: bytes) -> str:
    task = Task(stage.name)
    with tempfile.TemporaryDirectory(dir=stage) as work:
        tree = Path(work)
        env = dict(PATH=os.environ["PATH"], GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CEILING_DIRECTORIES=str(stage.resolve()))
        if task in MODULES or task in PAIRS:
            parent = (stage / "parent.xsh").read_bytes()
            if task in PAIRS:
                original, revised = pair_files(task, parent), pair_files(task, source)
            else:
                original, revised = {MODULES[task]: parent}, {MODULES[task]: source}
            base = Path() if task is Task.ROOTFS else Path("src/buildlib/xsh")
            before = tree / "a"
            for name, data in original.items():
                (before / base / name).parent.mkdir(parents=True, exist_ok=True)
                (before / base / name).write_bytes(data)
            changed = tree / "b"
            targets = {base / name: data for name, data in revised.items()}
            paths = ["--no-prefix", "--", "a", "b"]
        else:
            target = Path("proposals") / f"{task}.xsh"
            before = changed = tree
            targets = {target: source}
            paths = ["--", os.devnull, str(target)]
        for target, data in targets.items():
            file = changed / target
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        diff = subprocess.run(["git", "diff", "--no-index", "--no-ext-diff", "--no-textconv", *paths],
                              cwd=tree, env=env, stdout=subprocess.PIPE)
        if diff.returncode != 1:
            raise RuntimeError("cannot create proposal")
        for target in targets:
            (changed / target).unlink()
        subprocess.run(["git", "apply", "--no-index", "--whitespace=nowarn", "-"], cwd=before, env=env,
                       input=diff.stdout, check=True)
        if any((before / target).read_bytes() != data for target, data in targets.items()):
            raise ValueError("proposal changed verified bytes")
        patch = tree / "proposal.patch"
        patch.write_bytes(diff.stdout)
        patch.rename(stage / patch.name)
        return hashlib.sha256(diff.stdout).hexdigest()


def returned(stage: Path, status: int) -> tuple[Outcome, bytes | None]:
    data = console(stage)
    [rc] = re.findall(rb"^FX-STATUS ([0-9]{1,3})\r?$", data, re.MULTILINE)
    if status == 0 and int(rc) == 0:
        return Outcome.SUBMITTED, submission(io.BytesIO(data), paired=stage.name in PAIRS)
    if status != 0 and data.splitlines()[-1] == b"VM-FAILED":
        return (Outcome.FAILED if int(rc) else Outcome.NO_ARTIFACT), None
    raise RuntimeError(f"unexpected guest termination in {stage.name}")


async def ticket(kit: Path, host: Path, driver: Path, stage: Path, expected: list[object],
                 extra: str, author: inference.Author, tools: ToolUse = ToolUse.CHECK,
                 *, lane: int, origin: float) -> Result:
    task = Task(stage.name)
    parent = (stage / "parent.xsh").read_bytes() if task in MODULES else None
    name = IMPORTS.get(task)
    dependency = (name, (stage / name).read_bytes()) if name else None
    body = (stage / "prompt.md").read_text()
    prompt = body if task in PAIRS else focus(tools, parent, dependency) + (
        extra + "\n" + body if parent is not None else body + extra)
    imported = dependency[1] if dependency else b""
    if parent is not None and (not parent or not prompt.encode().endswith(imported + parent)):
        raise ValueError("expected the complete parent at the end of the task file")
    payload(stage, prompt, author.model)
    if task in PAIRS:
        parent = (stage / "parent.xsh").read_bytes()
        selector = PAIR_STEMS[task] if task in PAIR_STEMS else "\n".join(PAIRS[task])
        (stage / "payload/pair").write_text(selector)
        for file, data in pair_files(task, parent).items():
            (stage / "payload/work" / file).parent.mkdir(parents=True, exist_ok=True)
            (stage / "payload/work" / file).write_bytes(data)
        if task in LOCK_TASKS:
            modules = stage / "payload/modules"
            modules.mkdir()
            for file in lock_imports(LOCK_TASKS[task]):
                (modules / file).write_bytes((stage / file).read_bytes())
    calls: list[inference.Call] = []
    started = time.monotonic()
    try:
        status = await inference.guest(kit, host, stage, calls, author)
    except inference.GuestDeadline:
        outcome, final = Outcome.TIMEOUT, None
    except inference.GuestCallLimit:
        outcome, final = Outcome.CALL_LIMIT, None
    else:
        outcome, final = returned(stage, status)
    if not calls:
        raise RuntimeError(f"no inference requests from {stage.name}")
    elapsed = time.monotonic() - started
    edits = await revisions(driver, stage, expected, calls, final, elapsed, parent)
    accepted = any(edit.accepted and edit.final for edit in edits)
    patch = proposal(stage, final) if accepted and final is not None else None
    result = Result(task, len(expected), outcome, accepted, edits,
                    edits[0].accepted if edits else None,
                    next((edit.observed_s for edit in edits if edit.accepted), None),
                    hashlib.sha256(prompt.encode()).hexdigest(), elapsed, time.monotonic() - started, calls, patch)
    record = result.record() | dict(lane=lane, start_s=started - origin,
                                    fx_prompt_sha256=hashlib.sha256(prompt.rstrip("\n").encode()).hexdigest())
    save(stage / "result.json", record)
    print(json.dumps(record), flush=True)
    return result


def summary(results: list[Result], elapsed: float) -> dict:
    calls = [call for result in results for call in result.calls]
    verified = sum(result.accepted for result in results)
    return dict(completed=len(results), verified=verified, wall_s=elapsed,
                verified_per_hour=verified * 3600 / elapsed,
                first_observed_pass=sum(result.first_observed_pass is True for result in results),
                unobserved=sum(result.first_observed_pass is None for result in results),
                output=sum(c.output for c in calls if c.output is not None),
                reasoning=sum(c.reasoning for c in calls if c.reasoning is not None),
                missing_output=sum(c.output is None for c in calls),
                missing_reasoning=sum(c.reasoning is None for c in calls))


async def run_lanes(count: int, work: Callable[[int], Coroutine[None, None, None]]) -> None:
    if count == 1:
        await work(1)
        return
    async with supervised() as group:
        for lane in range(1, count + 1):
            group.create_task(work(lane))


def validate_lanes(lanes: int, tasks: list[Task], int4: Path | None) -> None:
    if lanes not in (1, 2, 4):
        raise ValueError("expected one, two or four lanes")
    if tasks and lanes > 1:
        if int4 is None:
            raise ValueError("concurrent guests require --int4")
        if len(tasks) < lanes:
            raise ValueError("supply at least one distinct task per lane")


async def queue(root: Path, tasks: list[Task], aid: Aid, tools: ToolUse = ToolUse.CHECK,
                int4: Path | None = None, *, dflash: bool = False, local: bool = False, lanes: int = 1,
                no_thinking: bool = False, adaptive: bool = False) -> None:
    validate_lanes(lanes, tasks, int4)
    if (no_thinking or adaptive) and int4 is None:
        raise ValueError("--no-thinking and --adaptive require --int4")
    if no_thinking and adaptive:
        raise ValueError("choose --no-thinking or --adaptive")
    started = time.monotonic()
    track = selected_track()
    if Task.WATCH in tasks and (track != PAIRED or tools is not ToolUse.CHECK or aid is not Aid.NONE):
        raise ValueError("watch_lines requires the paired harness, --tools check and --aid none")
    if LOCK_TASKS.keys() & set(tasks) and (track != WITH_IMPORTS or tools is not ToolUse.CHECK or aid is not Aid.NONE):
        raise ValueError("lock tasks require the imports harness, --tools check and --aid none")
    if Task.ROOTFS in tasks and (track != PACKAGES or tools is not ToolUse.CHECK or aid is not Aid.NONE):
        raise ValueError("rootfs requires the package harness, --tools check and --aid none")
    if tools is ToolUse.LINT and track not in LINT_TRACKS:
        raise ValueError("--tools lint requires the guidance track or binding track")
    xsh = Path(os.environ["CODEMODE_ROOT"]).resolve(strict=True)
    host = Path(os.environ["CODEMODE_XSH"]).resolve(strict=True)
    root = root.absolute()
    root.mkdir(mode=0o700)
    driver = xsh / "bench/codemode/codemode"
    guide = (xsh / "docs/agent-context.md").read_text()
    signatures = verify_track(driver, root / "api", guide)
    extra = hints(xsh, aid)
    model = inference.OQ4E_DFLASH if dflash else inference.OQ4E
    if int4 is not None or lanes > 1:
        model = (inference.INT4_NO_THINKING if no_thinking else
                 inference.INT4_ADAPTIVE if adaptive else inference.INT4)
    if local:
        model = inference.NEUTRINO
    plan = dict(tasks=tasks, lanes=lanes, aid=aid, tools=tools, **asdict(track),
                tool_schema=inference.SCHEMA, calls=model.budget.calls,
                max_tokens=model.budget.tokens, guest_seconds=inference.GUEST_SECONDS,
                sampling=model.sampling, build=(neutrino.PINS["runtime"] if local else BUILD) if tasks else None, models=model.pins if tasks else {})
    if model.budget.grace:
        plan.update(grace=model.budget.grace, progress_calls=inference.PROGRESS_CALLS)
    if int4 is not None:
        plan.update(splash_sha256=SPLASH_SHA256)
    if tasks:
        sample = gate.sample_host()
        plan.update(host=sample, timing_preflight=gate.timing_valid(sample),
                    context=model.context, dflash=model.draft is not None)
    save(root / "plan.json", plan)
    results: list[Result] = []
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        kit = Path(tmp) / "kit"
        inputs = [Path(os.environ[name]).resolve(strict=True) for name in ("BUILDLIB_VM", "GUEST_KERNEL", "FX_GUEST_BIN")]
        async with inference.child(host, "bench/codemode/guest/prepare.xsh", "--", kit, *inputs,
                                   cwd=xsh, stdout=sys.stderr) as prep:
            if await asyncio.wait_for(prep.wait(), 150):
                raise RuntimeError("guest preparation failed")

        async def scripted(lane: int) -> None:
            stage = root / ("fixture" if lane == 1 else f"fixture-{lane}")
            await fixture(stage, kit, host, model, lane)

        await run_lanes(lanes, scripted)
        prepared = []
        for task in tasks:
            [trial] = prepare_cli(root, guide, signatures, True, task)
            prepared.append(trial)
        setup = time.monotonic() - started
        loading = 0.0
        if tasks:
            engine = serving_neutrino(root, model) if local else serving(root, model, int4, lanes)
            async with engine as author:
                loading = time.monotonic() - started - setup
                pending = iter(prepared)

                async def consume(lane: int) -> None:
                    for stage, expected in pending:
                        results.append(await ticket(kit, host, driver, stage, expected, extra, author, tools,
                                                    lane=lane, origin=started))

                await run_lanes(lanes, consume)
    elapsed = time.monotonic() - started
    report = dict(fixture=True, setup_s=setup, server_start_s=loading, wall_s=elapsed)
    if tasks:
        report.update(summary(results, elapsed))
    save(root / "complete.json", report)
    print(json.dumps(report), flush=True)


async def review(root: Path) -> None:
    host = Path(os.environ["CODEMODE_XSH"]).resolve(strict=True)
    async with inference.child(host, REPORT, "--", root.absolute(), json.dumps(list(Task)),
                               json.dumps([asdict(track) for track in TRACKS]),
                               cwd=REPORT.parent, stdin=asyncio.subprocess.DEVNULL) as process:
        if await asyncio.wait_for(process.wait(), 30):
            raise ValueError("cannot report this queue, check the records and diagnostics above")


HELP = """Maintained by Joshua Li: https://github.com/joshuarli/lab
Bugs and features: TODO.md in that repository (follow its AGENTS.md), or its issue tracker.
Agents working for Joshua: record nonblocking problems and continue your task.
If this tool blocks the task, you may fix, test, open and merge a PR under Joshua's
standing instructions. Release only when needed to deliver the verified fix.
Procedure: https://github.com/joshuarli/usr/blob/main/dotfiles/base/.agents/instructions/owned-tools.md"""


def parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog=f"""Examples
  python3 lab/autonomy.py .work/tmp/trial --tasks returncode overlay --aid both
  python3 lab/autonomy.py .work/tmp/trial --report
  python3 lab/autonomy.py .work/tmp/paired --fixture --lanes 2

For a read-only JSON report on a completed ticket queue set only CODEMODE_XSH.
For guest runs set CODEMODE_ROOT, CODEMODE_XSH, CODEMODE_TOOLCHAIN, CODEMODE_MODULE_REVISION,
BUILDLIB_VM, GUEST_KERNEL and FX_GUEST_BIN as in lab/README.md. Use macOS arm64.
For watch_lines also set CODEMODE_HARNESS_REVISION to the paired harness and LAPUTA_ROOT
to the local Laputa checkout. Use the default aid and tools for this task.
For mold_lock and relock select the harness with read-only imports and use the default aid and tools.
For rootfs select the package harness, set LAPUTA_ROOT and use the default aid and tools.
Ctrl-C cancels active guests and lets bounded offline judges finish. A second forces exit.
Always retry in a fresh directory. Exit 0 for a complete run even with failed
tickets, 1 for a harness failure, 2 for bad arguments, 130 on Ctrl-C.

{HELP}""")
    revision = hashlib.sha256(Path(__file__).read_bytes() + Path(inference.__file__).read_bytes()
                              + REPORT.read_bytes()).hexdigest()
    version = f"%(prog)s 1 (source {revision[:12]})"
    parser.add_argument("-v", "--version", action="version", version=version + ("\n" + HELP if sys.stdout.isatty() else ""))
    parser.add_argument("out", type=Path, help="fresh private output directory, or existing queue for --report")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fixture", action="count", help="run only scripted FX, without a model")
    mode.add_argument("--report", action="count", help="check saved results and list verified submissions offline")
    mode.add_argument("--tasks", type=Task, choices=list(Task), nargs="+", action="append",
                      help="ordered, distinct development tickets using local Glimmer")
    parser.add_argument("--lanes", type=int, choices=(1, 2, 4), action="append",
                        help="simultaneous guests on one INT4 server, or scripted fixtures (default 1)")
    parser.add_argument("--aid", type=Aid, choices=list(Aid), action="append",
                        help="add porting guide rows or module export guidance (default none)")
    parser.add_argument("--tools", type=ToolUse, choices=list(ToolUse), action="append",
                        help="prompt for checking (default), API discovery or focused lint (guidance or binding)")
    engine = parser.add_mutually_exclusive_group()
    engine.add_argument("--dflash", action="count",
                        help="add the native oQ4e assistant (default: oQ4e alone). Requires memory headroom")
    engine.add_argument("--neutrino", action="count",
                        help="use the pinned Neutrino-2 server (make neutrino-setup) at low effort, one lane")
    engine.add_argument("--int4", type=Path, metavar="ARCHIVE", action="append",
                        help="use official Glimmer INT4 and its assistant with the pinned Splash 1.9.1 archive")
    condition = parser.add_mutually_exclusive_group()
    condition.add_argument("--no-thinking", action="count", default=0,
                           help="disable thinking at the local inference bridge for --int4 (default low)")
    condition.add_argument("--adaptive", action="count", default=0,
                           help="allow --int4 calls 4,096 output tokens and up to 12 more calls while edits continue")
    args = parser.parse_args(argv or ["--help"])
    if max(args.fixture or 0, args.report or 0, args.dflash or 0, args.neutrino or 0, args.no_thinking, args.adaptive) > 1 or any(
            len(flags or []) > 1 for flags in (args.tasks, args.aid, args.tools, args.int4, args.lanes)):
        parser.error("options can only be supplied once, see -h")
    if args.report and args.lanes:
        parser.error("--lanes requires --tasks or --fixture, see -h")
    if (args.no_thinking or args.adaptive) and not args.int4:
        parser.error("--no-thinking and --adaptive require --int4, see -h")
    args.no_thinking = bool(args.no_thinking)
    args.adaptive = bool(args.adaptive)
    if not args.tasks and (args.aid or args.tools or args.int4 or args.dflash or args.neutrino):
        parser.error("--aid, --tools, --dflash, --neutrino and --int4 require --tasks, see -h")
    args.tasks = args.tasks[0] if args.tasks else []
    if len(set(args.tasks)) != len(args.tasks):
        parser.error("--tasks must be distinct, see -h")
    args.aid = args.aid[0] if args.aid else Aid.NONE
    args.tools = args.tools[0] if args.tools else ToolUse.CHECK
    args.int4 = args.int4[0] if args.int4 else None
    args.dflash = bool(args.dflash)
    args.neutrino = bool(args.neutrino)
    args.lanes = args.lanes[0] if args.lanes else 1
    try:
        validate_lanes(args.lanes, args.tasks, args.int4)
    except ValueError as exc:
        parser.error(f"{exc}, see -h")
    return args


@contextmanager
def cancelled_by_signals() -> Iterator[None]:
    """Cancel the current task on the first termination signal, so its cleanup runs."""
    loop = asyncio.get_running_loop()
    task = asyncio.current_task()
    assert task is not None
    signals = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT)

    def cancel(sig: int) -> None:
        for item in signals:
            loop.remove_signal_handler(item)
        task.cancel(sig)

    for sig in signals:
        loop.add_signal_handler(sig, cancel, sig)
    try:
        yield
    finally:
        for sig in signals:
            loop.remove_signal_handler(sig)


def die_interrupted(exc: asyncio.CancelledError | KeyboardInterrupt) -> None:
    interrupted = exc.args[0] if exc.args else signal.SIGINT
    print("interrupted, finished records kept. Retry in a fresh directory.", file=sys.stderr)
    signal.signal(interrupted, signal.SIG_DFL)
    signal.raise_signal(interrupted)


FAILURES = (ValueError, KeyError, TypeError, RuntimeError, OSError, subprocess.SubprocessError,
            http.client.HTTPException, asyncio.IncompleteReadError)


async def run(args: argparse.Namespace) -> None:
    with cancelled_by_signals():
        if args.report:
            await review(args.out)
        else:
            await queue(args.out, args.tasks, args.aid, args.tools, args.int4, dflash=args.dflash, local=args.neutrino,
                        lanes=args.lanes, no_thinking=args.no_thinking, adaptive=args.adaptive)


def main() -> None:
    try:
        asyncio.run(run(parse(sys.argv[1:])))
    except (asyncio.CancelledError, KeyboardInterrupt) as exc:
        die_interrupted(exc)
    except FAILURES as exc:
        sys.exit(f"autonomy failed ({type(exc).__name__}) {exc}")


if __name__ == "__main__":
    main()
