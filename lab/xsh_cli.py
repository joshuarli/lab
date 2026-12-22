"""Development tickets graded against trusted references on synthetic data."""

from enum import StrEnum
import hashlib
import inspect
import json
from pathlib import Path
import re
import subprocess
import tempfile
from typing import BinaryIO
from unittest.mock import patch

import coding
import gate
import grading
import guest_inference
import lab
import omlx_build
import telemetry
import xsh_history
import xsh_telemetry

DRIVER = Path(__file__).with_name("xsh") / "cli_driver.xsh"
LOG = "stale\n"
CHILD = """printf 'out <%s>\\n' "$1"
printf 'err <%s>\\n' "$2" >&2
exit "$3"
"""


class Task(StrEnum):
    EVENTS = "inference_intervals"
    CHILD = "returncode"
    TREE = "overlay"
    SAVE = "write_json"
    PUBLISH = "publish"
    TAIL = "save_server_log"
    REPLACE = "replace_once"
    DEADLINE = "run_gate"
    LOGS = xsh_history.LOGS.entry
    CHANGES = xsh_history.CHANGES.entry
    CAPTURE = xsh_history.CAPTURE.entry
    GRAPH = xsh_history.GRAPH.entry
    REQUIRED = xsh_history.REQUIRED.entry
    DOCUMENT = xsh_history.DOCUMENT.entry
    REPLY = xsh_history.REPLY.entry
    SETTLE = "settle"
    CAUSES = "settle_tests"
    JSON = "python_json"
    QUOTED = "quoted"
    NUMBERS = "lock_numbers"
    WATCH = "watch_lines"
    MOLD = "mold_lock"
    RELOCK = "relock"
    ROOTFS = "rootfs"
    TARGET = xsh_history.TARGET.entry
    ASSETS = xsh_history.ASSETS.entry
    SUMS = xsh_history.SUMS.entry
    BUDGETS = xsh_history.BUDGETS.entry
    NATIVE = xsh_history.NATIVE.entry
    HOST = "parse_host"
    MEMORY = "memory_summary"


LOCK_TASKS = {Task.MOLD: "tool_cache", Task.RELOCK: "tool_lock"}
PAIR_STEMS = {Task.WATCH: "vm", **LOCK_TASKS}
PAIRS = {task: (f"{stem}.xsh", f"{stem}_test.xsh") for task, stem in PAIR_STEMS.items()}
PAIRS[Task.ROOTFS] = xsh_history.ROOTFS_FILES


def submission(stream: BinaryIO, *, paired: bool = False) -> bytes:
    transcript = stream.read(262145)
    if len(transcript) > 262144 or transcript.count(b"ARTIFACT ") != 1:
        raise ValueError("expected one artifact within a 256 KiB console capture")
    frame = re.search(rb"^ARTIFACT ([A-Za-z0-9+/= ]+)\r?\nVM-LINKED\r?\n?\Z", transcript, re.MULTILINE)
    if not frame:
        raise ValueError("missing complete guest result")
    return guest_inference.artifact(frame[1], paired=paired)


def prepare_tree(root: Path, guide: str) -> tuple[Path, list[object]]:
    source = inspect.getsource(coding.overlay)
    if hashlib.sha256(source.encode()).hexdigest() != "87970efef785cf15271a2ec2018b1c3c198b986a429a8340a6c3d93cb097c99e":
        raise ValueError("overlay reference changed")
    stage = root / Task.TREE
    stage.mkdir()
    prompt = ("Port the Python overlay function to a standalone XSH CLI taking TREE JSON. "
              "TREE exists. The second argument contains JSON text directly. It is an ordered array of "
              "[relative path, UTF-8 text] pairs with distinct paths. "
              "Apply in input order. Paths are safe and contain no dot or parent components. "
              "Create missing directories. Stop on the first filesystem error with XSH runtime status 3 "
              "and a diagnostic on stderr. Preserve earlier writes and unrelated files. "
              "Otherwise exit 0 silently. No external programs. Return the complete program only.\n"
              + source + "\n" + guide)
    cases = [{}, {"old": ""}, {"a/b/c": "one\n", "a/b/d": "two"},
             {"dir space/.hidden": "café\n", "old": "x\ny"},
             {"saved": "first", "old/blocked": "bad", "later": "never"},
             {"x/y": "file", "x": "directory conflict"}]
    expected: list[object] = []
    for case in cases:
        with tempfile.TemporaryDirectory(dir=stage) as tmp:
            room = Path(tmp)
            tree = room / "target tree"
            tree.mkdir()
            (tree / "old").write_text("before")
            (tree / ".keep").write_text("unrelated")
            status = 0
            try:
                coding.overlay(tree, {key: value.encode() for key, value in case.items()})
            except (FileExistsError, IsADirectoryError):
                status = 3
            entries = sorted([str(path.relative_to(room)), "dir" if path.is_dir() else "file",
                              "" if path.is_dir() else path.read_text()] for path in room.rglob("*"))
            expected.append(dict(status=status, stdout="", stderr=status != 0, tree=entries))
    (stage / "prompt.md").write_text(prompt)
    (stage / "main.xsh").write_bytes(DRIVER.with_name("tree_driver.xsh").read_bytes())
    (stage / "input.json").write_text(json.dumps([json.dumps(list(case.items())) for case in cases]))
    return stage, expected


def prepare_cli(root: Path, guide: str, signatures: str, guided: bool,
                task: Task | None = None) -> list[tuple[Path, list[object]]]:
    if task is Task.TREE:
        return [prepare_tree(root, guide)]
    if task in (Task.SAVE, Task.PUBLISH):
        return [prepare_files(root, task, guide, signatures if guided else "")]
    if task in (Task.TAIL, Task.REPLACE):
        return [prepare_log_files(root, task, guide, signatures if guided else "")]
    if task is Task.DEADLINE:
        return [prepare_deadline(root, guide)]
    if task is Task.SETTLE:
        return [xsh_history.prepare_settlement(root / task, guide)]
    if task is Task.CAUSES:
        return [xsh_history.prepare_causes(root / task, guide)]
    if task is Task.JSON:
        return [xsh_history.prepare_json(root / task, guide)]
    if task in (Task.QUOTED, Task.NUMBERS):
        return [xsh_history.prepare_diagnostic(root / task, guide)]
    if task is Task.WATCH:
        return [xsh_history.prepare_watch(root / task, guide)]
    if task in LOCK_TASKS:
        return [xsh_history.prepare_lock(root / task, guide, LOCK_TASKS[task])]
    if task is Task.ROOTFS:
        return [xsh_history.prepare_rootfs(root / task, guide)]
    if task in (Task.HOST, Task.MEMORY):
        return [xsh_telemetry.prepare(root, task, guide)]
    if task is not None and task in xsh_history.TICKETS:
        return [xsh_history.prepare(root, xsh_history.TICKETS[task], guide)]
    events = inspect.getsource(telemetry.inference_intervals)
    process = inspect.getsource(grading.Grader._returncode)
    if (hashlib.sha256(events.encode()).hexdigest() != "f30faa7b69a472dfb4dafc5a4c4ebcab7ac731e89b1dcc88601f991b3aea76e2"
            or hashlib.sha256(process.encode()).hexdigest() != "fb1dc9552329be528277d5686565a809ca0bb1308297fa7aae9b3ce2497d8098"):
        raise ValueError("CLI reference changed")
    common = ("Return one complete standalone XSH program. No Python or shell implementation. "
              "Read positional args in order. Preserve the input and unrelated files. No extra output. ")
    event_prompt = ("Port this function as a CLI taking EVENTS_PATH OFFSET. Print one JSON array of pairs and a newline. "
                    "Offset and _elapsed are decimal floats. Lines beginning with { are valid JSON objects. "
                    "Do not run external programs.\n" + events)
    process_prompt = ("Port the normal completion path as a CLI taking LOG_PATH EXECUTABLE ARG... . "
                      "Run the supplied executable exactly once with the supplied arguments in the current directory. "
                      "The fixture executable is /bin/sh running a supplied test child, never evaluate argument text. "
                      "It emits UTF-8 stdout then stderr and exits normally within a second. Overwrite LOG_PATH with "
                      "stdout then stderr. Exit with the child's status. Omit timeout and environment setup.\n" + process)
    start = '{"type":"turn_start","_elapsed":1.5}\n'
    stop = '{"type":"result","_elapsed":4.0}\n'
    logs = [("", "0.0"), (stop + start, "-1.0"), (start + stop + stop, "0.5"),
            ("skip\n" + start + '{}\n' + stop + start + stop, "2.0"),
            (start + start.replace("1.5", "2.5") + stop.rstrip(), "-0.5")]
    commands = [["ok", "", "0"], ["two words", "error", "7"], ["$HOME", "*", "1"], ["", "-n", "0"]]
    trials = []
    for name, prompt in [(Task.EVENTS, event_prompt), (Task.CHILD, process_prompt)]:
        if task is not None and task is not name:
            continue
        stage = root / name
        stage.mkdir()
        text = common + prompt + "\n" + guide
        if guided:
            text += "\nVerified XSH API signatures and example\n" + signatures + "\n" + DRIVER.with_name("cli_example.xsh").read_text()
        (stage / "prompt.md").write_text(text)
        (stage / "main.xsh").write_bytes(DRIVER.read_bytes())
        inputs = []
        expected = []
        with tempfile.TemporaryDirectory(dir=stage) as tmp:
            work = Path(tmp)
            source = work / "input file"
            log = work / "run.log"
            if name is Task.EVENTS:
                for data, offset in logs:
                    inputs.append(dict(input=data, argv=[source.name, offset]))
                    source.write_text(data)
                    pairs = telemetry.inference_intervals(source, float(offset))
                    expected.append(["0", json.dumps(pairs) + "\n", "", data, LOG, "input file,run.log"])
            else:
                source.write_text(CHILD)
                grader = grading.Grader(Path("/bin/sh"), work, work, work)
                for command in commands:
                    arguments = [source.name, *command]
                    inputs.append(dict(input=CHILD, argv=[log.name, "/bin/sh", *arguments]))
                    log.write_text(LOG)
                    status = grader._returncode(arguments, work, log)
                    expected.append([str(status), "", "", CHILD, log.read_text(), "input file,run.log"])
        (stage / "input.json").write_text(json.dumps(inputs))
        trials.append((stage, expected))
    return trials


def file_entries(room: Path, *, binary: bool = False) -> list[list[str]]:
    entries = []
    for path in room.rglob("*"):
        name = str(path.relative_to(room))
        if path.is_symlink():
            target = path.readlink()
            if target.is_absolute():
                entries.append([name, "absolute", str(target.relative_to(room))])
            else:
                entries.append([name, "link", str(target)])
        elif path.is_dir():
            entries.append([name, "dir", ""])
        else:
            entries.append([name, "file", path.read_bytes().hex() if binary else path.read_text()])
    return sorted(entries)


def prepare_log_files(root: Path, task: Task, guide: str, signatures: str) -> tuple[Path, list[object]]:
    inputs: list[tuple[bytes | None, list[str]]]
    if task is Task.TAIL:
        source = inspect.getsource(lab.save_server_log)
        digest = "ba948199f66e0799312c08ec6b53a2bd4276b634465846c3e42fe273271f96a9"
        contract = ("Port save_server_log as a CLI taking RUN OUTDIR OFFSET. Both paths name directories. "
                    "Copy server.log from the nonnegative decimal byte offset to EOF, possibly zero bytes. "
                    "Preserve arbitrary binary data. Follow file symlinks. Do not create directories.")
        inputs = [(data, ["run dir", dest, str(offset)]) for data, dest, offset in (
            (b"", "out", 0), (b"x\0\xff\r\n", "new", 0), ("☃☃".encode(), "out", 1),
            (b"log", "out", 3), (b"log", "out", 15), (b"one\ntwo", "via", 4),
            (None, "out", 0), (b"abc", "none", 1), (b"abc", "blocked", 0),
        )]
    elif task is Task.REPLACE:
        source = inspect.getsource(lab.replace_once)
        digest = "934033f37aaa946f1e88cc4f67bc5a0cf2507894a89082359715f456e2481682"
        contract = ("Port replace_once as a CLI taking PATH OLD NEW. Replace only the first literal occurrence. "
                    "OLD is nonempty. Follow file symlinks. Use Python's strict UTF-8 and universal newline "
                    "reading, with LF on write. Missing text, decoding and filesystem errors leave files unchanged.")
        path = "run dir/server.log"
        inputs = [
            (b"x-x", [path, "x", "xy"]), (b"aaaa", [path, "aa", ""]),
            ("café☃☃".encode(), ["alias", "☃", "$HOME"]),
            (b"a.* b.*\n", [path, ".*", "\\1"]), (b"x\r\ny\rz", [path, "x\ny", "changed"]),
            (b"none\r\n", [path, "missing", "x"]), (b"\xffa", [path, "a", "x"]),
            (None, [path, "abc", ""]), (b"abc", ["out", "abc", ""]),
        ]
    else:
        raise ValueError(f"unknown log operation {task}")
    if hashlib.sha256(source.encode()).hexdigest() != digest:
        raise ValueError(f"{task} reference changed")
    stage = root / task
    stage.mkdir()
    prompt = (contract + " Preserve unrelated entries and leave no temporary files. On success exit 0 silently. "
              "On error exit 3 with a diagnostic on stderr and no stdout. Use only XSH built-ins. "
              "Return one complete program.\n" + source + "\n" + guide + "\n" + signatures)
    (stage / "prompt.md").write_text(prompt)
    (stage / "main.xsh").write_bytes(DRIVER.with_name("log_files_driver.xsh").read_bytes())
    (stage / "input.json").write_text(json.dumps([
        dict(data=list(data) if data is not None else None, argv=argv) for data, argv in inputs
    ]))
    expected: list[object] = []
    for data, (first, second, third) in inputs:
        with tempfile.TemporaryDirectory(dir=stage) as tmp:
            room = Path(tmp).resolve()
            for name in ("run dir", "out", "new", "via", "blocked/server.log"):
                (room / name).mkdir(parents=True)
            if data is not None:
                (room / "run dir/server.log").write_bytes(data)
            (room / "out/server.log").write_bytes(b"old contents")
            (room / ".keep").write_bytes(b"keep")
            (room / "alias").symlink_to("run dir/server.log")
            (room / "via/server.log").symlink_to("../out/server.log")
            status = 0
            try:
                if task is Task.TAIL:
                    with patch.object(lab, "RUN", room / first):
                        lab.save_server_log(room / second, int(third))
                else:
                    lab.replace_once(room / first, second, third)
            except (FileNotFoundError, IsADirectoryError, UnicodeDecodeError):
                status = 3
            except RuntimeError as error:
                if task is not Task.REPLACE or not str(error).startswith("injection target absent in "):
                    raise
                status = 3
            expected.append(dict(status=status, stdout="", stderr=status != 0, tree=file_entries(room, binary=True)))
    return stage, expected


def prepare_files(root: Path, task: Task, guide: str, signatures: str) -> tuple[Path, list[object]]:
    if task is Task.SAVE:
        source = inspect.getsource(lab.write_json)
        digest = "6e2fb84200da0367b56b870244a56ee04d5d90c0ead405b7ae0e6ea5fea796c0"
        contract = ("Port write_json as a CLI taking PATH JSON_TEXT. JSON_TEXT contains valid JSON with string, "
                    "integer, bool, null, list and object values. Match Python formatting byte for byte including "
                    "key order, ASCII escaping and the final newline. Replace the path atomically, including when "
                    "it is a symlink. Create missing parents.")
        inputs = [["old", "{}"], ["reports and data/a/b/.run.json", '{"z":1,"a":[true,null,"café"]}'],
                  ["empty/job", '[{"n":-2},"a\\nb",false]'], ["live", '"snow ☃"'],
                  ["old/item.json", "[]"], ["empty", "null"]]
    else:
        source = inspect.getsource(omlx_build.publish)
        digest = "d1f1460e4fcae7b691a62827a3bfedf756bf9bf919271781953fff62715cfd45"
        contract = ("Port publish as a CLI taking ROOT DEST. Replace DEST with an absolute symlink to the "
                    "canonical existing ROOT using a temporary sibling and one rename. Preserve the destination "
                    "on failure. Do not create missing parents. Use a fresh temporary name. No concurrent writers.")
        inputs = [["build one", "new"], ["alias", "live"], ["build one", "old"],
                  ["missing", "live"], ["build one", "empty"], ["alias", "none/current"]]
    if hashlib.sha256(source.encode()).hexdigest() != digest:
        raise ValueError(f"{task} reference changed")
    stage = root / task
    stage.mkdir()
    prompt = (contract + " Preserve unrelated entries and leave no temporary files. On success exit 0 silently. "
              "On filesystem errors exit 3 with a diagnostic on stderr and no stdout. Use only XSH built-ins. "
              "Return one complete program.\n" + source + "\n" + guide + "\n" + signatures)
    (stage / "prompt.md").write_text(prompt)
    (stage / "main.xsh").write_bytes(DRIVER.with_name("files_driver.xsh").read_bytes())
    return stage, file_cases(stage, task, inputs)


def file_cases(stage: Path, task: Task, inputs: list[list[str]]) -> list[object]:
    if task not in (Task.SAVE, Task.PUBLISH):
        raise ValueError(f"not a file operation {task}")
    (stage / "input.json").write_text(json.dumps(inputs))
    expected: list[object] = []
    for first, second in inputs:
        with tempfile.TemporaryDirectory(dir=stage) as tmp:
            room = Path(tmp).resolve()
            (room / ".keep").write_text("untouched\n")
            (room / "old").write_text("before")
            (room / "empty").mkdir()
            (room / "build one").mkdir()
            (room / "build one/info").write_text("version\n")
            (room / "alias").symlink_to("build one")
            (room / "live").symlink_to("old")
            status = 0
            try:
                if task is Task.SAVE:
                    lab.write_json(room / first, json.loads(second))
                else:
                    omlx_build.publish(room / first, room / second)
            except (FileNotFoundError, FileExistsError, IsADirectoryError):
                status = 3
            expected.append(dict(status=status, stdout="", stderr=status != 0, tree=file_entries(room)))
    return expected


SUPERVISED = """printf 'started\\n' >> starts
printf 'out <%s>\\n' "$1"
printf 'err <%s>\\n' "$1" >&2
if test "$2" = wait; then
    sleep 30 &
    echo "$!" > worker.pid
    wait
    exit 42
fi
exit "$2"
"""


def prepare_deadline(root: Path, guide: str) -> tuple[Path, list[object]]:
    source = inspect.getsource(gate.run_gate)
    helpers = [inspect.getsource(gate.group_alive), inspect.getsource(gate.terminate_group)]
    if [hashlib.sha256(s.encode()).hexdigest() for s in (source, *helpers)] != [
        "51767ae73db32a46e4f370ee46a96b74c9ae827e2d4274967399ea63d578237d",
        "3544a22c1575ef182765a796a96ebee4f1680ad007549049dfd6972598e16f6c",
        "5f5c5d4a87065849453a5ad22f5c1bbe204c22e68fb0c0782f376c66e6b2e4dc",
    ]:
        raise ValueError("run_gate reference changed")
    prompt = ("Port the normal completion and deadline paths of run_gate to a standalone XSH CLI taking "
              "LOG_DIR EXECUTABLE ARG... . LOG_DIR already exists. Run the supplied executable exactly once "
              "in the current directory with literal argv and closed stdin. Start a new session. Overwrite "
              "LOG_DIR/check.out and LOG_DIR/check.err with the respective streams, preserving partial data on "
              "timeout. Limit the whole process group to one second. On timeout stop the child and its workers "
              "before returning, print timeout and exit 124. Otherwise print pass for exit 0 or fail for nonzero "
              "and exit with the child's code. Each label is one line. No other output. No telemetry or "
              "post-completion leak classification. Use XSH without external helpers.\n" + source + "\n" + guide)
    stage = root / Task.DEADLINE
    stage.mkdir()
    (stage / "prompt.md").write_text(prompt)
    (stage / "main.xsh").write_bytes(DRIVER.with_name("deadline_driver.xsh").read_bytes())
    inputs = []
    expected: list[object] = []
    for value, mode in [("ok", "0"), ("$HOME *", "7"), ("", "1"), ("two words", "wait")]:
        argv = ["/bin/sh", "test child", value, mode]
        inputs.append(dict(script=SUPERVISED, argv=argv))
        with tempfile.TemporaryDirectory(dir=stage) as tmp:
            room = Path(tmp)
            script = room / "test child"
            script.write_text(SUPERVISED)
            logs = room / "gate logs"
            logs.mkdir()
            for suffix in ("out", "err"):
                (logs / f"check.{suffix}").write_text("stale")
            trial = gate.Gate("check", "edit", 1, False, "", lambda _: argv, room)
            result = gate.run_gate(trial, gate.Context("", "", ""), logs)
            timed = result["status"] == "timeout"
            if timed != (mode == "wait") or result["status"] == "leaked":
                raise RuntimeError("unexpected reference process lifetime")
            if timed:
                pid = int((room / "worker.pid").read_text())
                state = subprocess.run(["ps", "-p", str(pid), "-o", "stat="], stdout=subprocess.PIPE, check=False)
                if state.returncode not in (0, 1) or state.stdout and not state.stdout.strip().startswith(b"Z"):
                    raise RuntimeError("reference failed to reap the test worker")
            expected.append(dict(status=124 if timed else result["exit_code"], stdout=result["status"] + "\n",
                                 stderr="", child_out=(logs / "check.out").read_text(), child_err=(logs / "check.err").read_text(),
                                 starts=(room / "starts").read_text(), running=False, deadline=True, script=script.read_text(),
                                 names=sorted(str(path.relative_to(room)) for path in room.rglob("*"))))
    (stage / "input.json").write_text(json.dumps(inputs))
    return stage, expected
