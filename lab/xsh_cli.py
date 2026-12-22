"""Development CLI ports graded against trusted Python on synthetic data."""

import hashlib
import inspect
import json
from pathlib import Path
import tempfile

import grading
import telemetry

DRIVER = Path(__file__).with_name("xsh") / "cli_driver.xsh"
LOG = "stale\n"
CHILD = """printf 'out <%s>\\n' "$1"
printf 'err <%s>\\n' "$2" >&2
exit "$3"
"""


def prepare_cli(root: Path, guide: str, signatures: str, guided: bool) -> list[tuple[Path, list[object]]]:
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
    for name, prompt in [("inference_intervals", event_prompt), ("returncode", process_prompt)]:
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
            if name == "inference_intervals":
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
