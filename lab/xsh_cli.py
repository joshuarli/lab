"""Development CLI ports graded against trusted Python on synthetic data."""

import base64
from enum import StrEnum
import hashlib
import inspect
import json
from pathlib import Path
import re
import tempfile
from typing import BinaryIO

import coding
import grading
import telemetry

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


def submission(stream: BinaryIO) -> bytes:
    transcript = stream.read(262145)
    if len(transcript) > 262144 or transcript.count(b"ARTIFACT ") != 1:
        raise ValueError("expected one artifact within a 256 KiB console capture")
    frame = re.search(rb"^ARTIFACT ([A-Za-z0-9+/=]{4,21848})\r?\nVM-LINKED\r?\n?\Z", transcript, re.MULTILINE)
    if not frame:
        raise ValueError("missing complete guest result")
    source = base64.b64decode(frame[1], validate=True)
    if not 0 < len(source) <= 16384 or b"\0" in source:
        raise ValueError("expected a nonempty XSH program up to 16 KiB without NULs")
    source.decode("utf-8")
    return source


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
