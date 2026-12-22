"""Grade stateless XSH ports and maintenance edits in offline Code Mode."""

import argparse
from dataclasses import asdict, dataclass, replace
from enum import StrEnum
import hashlib
import inspect
from itertools import product
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import BinaryIO

import coding
import telemetry
from xsh_cli import PAIRS, Task, prepare_cli, prepare_tree, submission

DOC_RULE = "\nUse ##! for module documentation, ## immediately before an export, and ordinary # comments for private helpers.\n"


@dataclass(frozen=True)
class Track:
    module_revision: str
    harness: str
    guide: str
    api: str


CONTROL = Track(
    module_revision="61a68cd9f4e18931cd198e584bf93bf8f06a10f1",
    harness="aadc9cab8a6330712048ff75741599877cec728c",
    guide="047e0ddece6a8bd2c344f33f9743fa55838175bca24d802025497a4909ef324f",
    api="a656511bf21c3aea9e160a409ab83aefb4d2031de8d6dc1cce28ea63dbdfec67",
)
GUIDANCE = Track(
    module_revision="b5a8b69a29b1f8e3aa75ed0c177e92cccfe6a808",
    harness="5c0abaf4a9b504b2652282c23b03820ea9ee052f",
    guide="a8a2413ff4f03316a9dec2f09a19fd1f475802e282edfd8829eb31397dc20e44",
    api=CONTROL.api,
)
BINDING = Track(
    module_revision="bcdf9b71c45a7617005ab7ddee4e40a87d749646",
    harness="0f3e2d89418541f4f89400f3fb8b79508b53693f",
    guide=GUIDANCE.guide,
    api=GUIDANCE.api,
)
PAIRED = replace(BINDING, harness="c0c57e85ab45ef6f301e60360e0037e45a520442")
WITH_IMPORTS = replace(BINDING, harness="7c99d4a59ca1ee77392682c5a91c2aa22f8c44df")
PACKAGES = replace(BINDING, harness="5cbc5dcfff4fc23d504f5dfc888b1a51a606d6c1")
BINDING_TRACKS = (BINDING, PAIRED, WITH_IMPORTS, PACKAGES)
LINT_TRACKS = (GUIDANCE, *BINDING_TRACKS)
TRACKS = (CONTROL, *LINT_TRACKS)


def selected_track() -> Track:
    revision = os.environ.get("CODEMODE_MODULE_REVISION")
    harness = os.environ.get("CODEMODE_HARNESS_REVISION")
    for track in TRACKS:
        if track.module_revision == revision and (harness is None or harness == track.harness):
            return track
    raise ValueError("expected a qualified CODEMODE_MODULE_REVISION and matching harness in CODEMODE_HARNESS_REVISION")


class Guidance(StrEnum):
    BASE = "base"
    GUIDED = "guided"


@dataclass(frozen=True)
class Port:
    name: str
    digest: str
    argument: str
    result: str
    contract: str
    cases: list[str] | list[list[list[float]]]


PORTS = (
    Port("battery_percent", "c261272e8c89d9e9f468dea27d01a5d16e3449d42b427da5f824801a786ec3b0",
         "Str", "Int?", "ASCII pmset text with up to nine consecutive digits.",
         ["", "100%", "0%;", "Now 78%; charging", "1% ; 2%;", "x007%; 99%;", "a\n-3%;", "12.34%;"]),
    Port("overlap_seconds", "15cd7ab01859d0cd230e6ad3da7302269158f2316d1f293401448a0da5ae4691",
         "List[List[Float]]", "Map[Float]",
         "Positive-duration intervals with half-second endpoints. Use decimal string keys.",
         [[], [[0.0, 1.5]], [[1.0, 2.0], [2.0, 3.0]], [[2.0, 4.0], [0.5, 3.5]],
          [[0.0, 1.0], [0.0, 1.0]], [[2.0, 7.0], [1.0, 4.0], [3.0, 4.0], [8.0, 9.5]]]),
)


def prepare(task: Port, stage: Path, guide: str) -> list[object]:
    reference = getattr(telemetry, task.name)
    source = inspect.getsource(reference)
    if (hashlib.sha256(source.encode()).hexdigest() != task.digest
            or hashlib.sha256(guide.encode()).hexdigest() != selected_track().guide):
        raise ValueError("frozen reference or XSH guide changed")
    prompt = (f"Port the Python function below to one XSH module. {task.contract}\n"
              f"Signature: export pure {task.name}(value: {task.argument}) -> {task.result}\n"
              "Include ##! module and ## function docs. No imports, top-level actions, or Python fallback. "
              "Return only the complete module.\n\nimport re\n\n" + source + "\n" + guide)
    inputs = json.dumps(task.cases) if task.name == "overlap_seconds" else "json.decode(args[0])?.require(List[Str])?"
    driver = f"""use solution
pure verify(value: {task.argument}) -> {task.result} {{ solution.{task.name}(value) }}
let cases: List[{task.argument}] = {inputs}
for item in cases {{
  print (json.encode(verify(item))?)
}}
"""
    stage.mkdir()
    (stage / "main.xsh").write_text(driver)
    (stage / "input.json").write_text(json.dumps(task.cases))
    (stage / "prompt.md").write_text(prompt)
    return [reference(case) for case in task.cases]


def prepare_maintenance(stage: Path, guide: str, doc_rule: bool = False) -> list[object]:
    if hashlib.sha256(guide.encode()).hexdigest() != selected_track().guide:
        raise ValueError("frozen XSH guide changed")
    source = Path(__file__).with_name("xsh").joinpath("first_executed.xsh").read_text()
    prompt = ("Fix this XSH module. The first-executed metric forgives only static checker rejections. "
              "A missing answer counts as an unsuccessful attempt. Preserve the exported interface and "
              "update the documentation. Return the complete module only.\n\n" + source + "\n" + guide)
    if doc_rule:
        prompt += DOC_RULE
    statuses = ("correct", "wrong", "failed", "rejected", "no-answer", "infra-error", "provider-error")
    histories = [row for size in range(4) for row in product(statuses, repeat=size)]
    stage.mkdir()
    (stage / "prompt.md").write_text(prompt)
    (stage / "input.json").write_text(json.dumps([{"statuses": row} for row in histories]))
    (stage / "main.xsh").write_text("""use solution
pure verify(value: solution.Cell) -> Bool { solution.first_executed(value) }
for item in json.decode(args[0])?.require(List[solution.Cell])? {
  print (json.encode(verify(item))?)
}
""")
    return [next((status for status in row if status != "rejected"), None) == "correct" for row in histories]


def prepare_transfer(root: Path, guide: str, guided: bool) -> list[tuple[Path, list[object]]]:
    source = inspect.getsource(coding.failed_ids)
    if hashlib.sha256(source.encode()).hexdigest() != "56c54f62febd52278d58f9fe5313d6df2979742ef32b6b66560748baff7c1675":
        raise ValueError("failure parser changed")
    if hashlib.sha256(guide.encode()).hexdigest() != selected_track().guide:
        raise ValueError("frozen XSH guide changed")
    port = root / "failed_ids"
    defect = root / "fence"
    port.mkdir()
    defect.mkdir()
    logs = ["", "FAILED", "ERROR ", "PASSED ok\n failed x", "ERROR  two spaces", "FAILED x\nFAILED x",
            "ERROR b - details\nFAILED a\nERROR b", "FAILED file.py::test[a] - err\r\nERROR Z::x\r\n",
            "FAILED\tbad\nFAILED x\ty\nERROR x", "FAILED case 1\nERROR case 2\nFAILED 3"]
    replies = [" no fence ", "```xsh\n\n```", "```\nx\n```\n```\ny\n```", "before\n```xsh\ninline ``` only"]
    replies += ["intro\n```xsh\n" + body + "\n" + " " * n + "```\ntail" for n in range(5)
                for body in ["abc", 'print "```"\nprint "more"', "delta\n    ```\necho"]]
    example = Path(__file__).with_name("module_example.xsh").read_text()
    port_prompt = ("Port this function to one XSH module. Export pure failed_ids(output: Str) -> List[Str]. "
                   "Return the set as a sorted list without duplicates. ASCII logs with LF or CRLF. "
                   "Preserve Python splitting behavior including empty IDs. Include module and export docs. "
                   "Return the complete module only.\n\n" + source + "\n" + guide)
    original = Path(__file__).with_name("xsh").joinpath("fence.xsh").read_text()
    fix_prompt = ("Fix the XSH module below. Backticks inside a program truncate the extracted code. "
                  "Only a line starting with zero to three spaces followed by three backticks closes a block. "
                  "Preserve opening, trimming and fallback behavior. Keep both functions and document them. "
                  "Return the complete module only.\n\n" + original + "\n" + guide)
    if guided:
        port_prompt += "\nVerified XSH module example for syntax and conversions:\n\n" + example
        fix_prompt += DOC_RULE
    for stage, prompt, inputs, result_type, function in (
        (port, port_prompt, logs, "List[Str]", "failed_ids"),
        (defect, fix_prompt, replies, "Str", "extract"),
    ):
        (stage / "prompt.md").write_text(prompt)
        (stage / "input.json").write_text(json.dumps(inputs))
        (stage / "main.xsh").write_text(f"""use solution
pure verify(value: Str) -> {result_type} {{ solution.{function}(value) }}
for item in json.decode(args[0])?.require(List[Str])? {{
  print (json.encode(verify(item))?)
}}
""")
    fence = re.compile(r"(?sm)```[^\n`]*\n(.*?)^ {0,3}```")
    return [(port, [sorted(coding.failed_ids(log)) for log in logs]),
            (defect, [(m.group(1) if (m := fence.search(reply)) else reply).strip() for reply in replies])]


def verify_track(driver: Path, stage: Path, guide: str) -> str:
    track = selected_track()
    if hashlib.sha256(guide.encode()).hexdigest() != track.guide:
        raise ValueError("frozen XSH guide changed")
    xsh = driver.parents[2]
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=xsh, text=True).strip()
    status = subprocess.check_output(["git", "status", "--porcelain", "--", "bench/codemode/guest",
                                      "bench/codemode/harness_xsh", "bench/codemode/codemode",
                                      "docs/agent-context.md", "docs/python-porting-guide.md"], cwd=xsh)
    if rev != track.harness or status:
        raise ValueError(f"expected clean Code Mode harness and guides at {track.harness}")
    stage.mkdir()
    (stage / "input.json").write_text("[]")
    (stage / "solution.xsh").touch()
    (stage / "main.xsh").write_text("run xsht api --strict method:Path.read_text method:Path.write "
                                    "api:json.decode api:json.encode language:stream.sort-by\n")
    subprocess.run([driver, "module", stage], check=True)
    ran = json.loads((stage / "execution.json").read_text())
    if (ran["exit"] != 0 or ran["timed_out"] or ran["stderr"]
            or hashlib.sha256(ran["stdout"].encode()).hexdigest() != track.api):
        raise ValueError("XSH API changed")
    return "\n".join(line for line in ran["stdout"].splitlines() if line.startswith("signature:"))


def unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate object key in result")
    return fields


def grade(stage: Path, expected: list[object]) -> bool:
    ran = json.loads((stage / "execution.json").read_text())
    if ran["timed_out"] or ran["exit"] != 0 or ran["stderr"]:
        return False
    rows = ran["stdout"].removesuffix("\n").split("\n") if ran["stdout"] else []
    if len(rows) != len(expected):
        return False
    try:
        actual = [json.loads(line, object_pairs_hook=unique_fields) for line in rows]
        if stage.name == Task.EVENTS:
            for row in actual:
                if not isinstance(row, list) or len(row) != 6 or not isinstance(row[1], str):
                    return False
                text = row[1]
                if not text.endswith("\n") or text[:-1].rstrip(" \r\t").endswith("\n"):
                    return False
                row[1] = json.dumps(json.loads(text, object_pairs_hook=unique_fields), allow_nan=False) + "\n"
        observed = json.dumps(actual, sort_keys=True, allow_nan=False)
    except (ValueError, RecursionError):
        return False
    return observed == json.dumps(expected, sort_keys=True, allow_nan=False)


def replay(root: Path, xsh: Path, task: Task, stream: BinaryIO) -> bool:
    source = submission(stream, paired=task in PAIRS)
    root.mkdir(mode=0o700)
    driver = xsh / "bench/codemode/codemode"
    guide = (xsh / "docs/agent-context.md").read_text()
    signatures = verify_track(driver, root / "api", guide)
    [(stage, expected)] = prepare_cli(root, guide, signatures, True, task)
    (stage / "solution.xsh").write_bytes(source)
    subprocess.run([driver, "module", stage], check=True)
    accepted = grade(stage, expected)
    result = dict(task=task, cases=len(expected), accepted=accepted, **asdict(selected_track()),
                  source_sha256=hashlib.sha256(source).hexdigest())
    partial = stage / "result.tmp"
    partial.write_text(json.dumps(result, indent=2))
    partial.rename(stage / "result.json")
    print(json.dumps(result))
    return accepted


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Example: python3 lab/xsh_port.py .work/ports-a --xsh ../xsh --model MODEL. "
        "Ctrl-C stops the run. Use a fresh output directory for each run."))
    parser.add_argument("out", type=Path, help="new private output directory")
    parser.add_argument("--xsh", type=Path, required=True, help="XSH checkout with the Code Mode module command")
    parser.add_argument("--model", help="exact loopback oMLX model ID for authoring")
    variant = parser.add_mutually_exclusive_group()
    parser.add_argument("--repair-from", type=Path, help="repair static failures from a matching low-effort run, skipping passes")
    variant.add_argument("--off", action="store_true", help="request disabled thinking on the first pass")
    variant.add_argument("--example", action="store_true", help="append the checked conversion example at low effort")
    variant.add_argument("--maintenance", nargs="?", const="base", choices=("base", "doc-rule"),
                         help="run the reduced historical defect with optional comment guidance")
    variant.add_argument("--transfer", type=Guidance, choices=Guidance, help="test guidance on fresh development tasks")
    variant.add_argument("--cli", type=Guidance, choices=Guidance, help="port event parsing and process logging CLIs")
    variant.add_argument("--tree", action="store_true", help="port the filesystem overlay CLI")
    variant.add_argument("--guest", type=Task, choices=Task, help="grade a guest console capture on stdin offline")
    args = parser.parse_args()
    if args.guest:
        if args.model or args.repair_from:
            parser.error("guest replay cannot request inference or repairs")
        try:
            accepted = replay(args.out, args.xsh, args.guest, sys.stdin.buffer)
        except (ValueError, OSError) as error:
            parser.error(str(error))
        raise SystemExit(0 if accepted else 1)
    if not args.model:
        parser.error("authoring requires --model")
    if args.repair_from and args.off:
        parser.error("repair requires low effort")
    driver = args.xsh / "bench/codemode/codemode"
    guide = (args.xsh / "docs/agent-context.md").read_text()
    if args.out.exists():
        parser.error("choose a fresh output directory")
    track = selected_track()
    args.out.mkdir(mode=0o700)
    signatures = verify_track(driver, args.out / "api", guide)
    if args.tree:
        trials = [prepare_tree(args.out, guide)]
    elif args.cli:
        trials = prepare_cli(args.out, guide, signatures, args.cli is Guidance.GUIDED)
    elif args.transfer:
        trials = prepare_transfer(args.out, guide, args.transfer is Guidance.GUIDED)
    elif args.maintenance:
        stage = args.out / "first_executed"
        trials = [(stage, prepare_maintenance(stage, guide, args.maintenance == "doc-rule"))]
    else:
        trials = [(args.out / port.name, prepare(port, args.out / port.name, guide)) for port in PORTS]
    for stage, expected in trials:
        if args.example:
            with (stage / "prompt.md").open("a") as prompt:
                prompt.write("\nVerified XSH module example for syntax and conversions:\n\n")
                prompt.write(Path(__file__).with_name("module_example.xsh").read_text())
        if args.repair_from:
            previous = args.repair_from / stage.name
            first = json.loads((previous / "result.json").read_text())
            request = json.loads((previous / "reply.json").read_text())["attestation"]["requested"]
            if any(first.get(key) != value for key, value in asdict(track).items()):
                raise ValueError("repair requires the same development track")
            if request["model"] != args.model or request["reasoning"] != "low" or first["repair"] or any(
                (previous / name).read_bytes() != (stage / name).read_bytes()
                for name in ("prompt.md", "main.xsh", "input.json")
            ):
                raise ValueError("expected a first attempt with the same model, prompt and fixtures")
            if first["accepted"]:
                continue
            feedback = subprocess.run([driver, "module-feedback", previous], stdout=subprocess.PIPE, check=True)
            (stage / "prompt.md").write_bytes(feedback.stdout)
        subprocess.run([driver, "module", stage, args.model, *(["--off"] if args.off else [])], check=True)
        reply = json.loads((stage / "reply.json").read_text())
        answered = (stage / "solution.xsh").exists()
        result = dict(model=args.model, task=stage.name, maintenance=args.maintenance,
                      cli=args.cli, transfer=args.transfer, **asdict(track), cases=len(expected),
                      prompt=hashlib.sha256((stage / "prompt.md").read_bytes()).hexdigest(),
                      usage=reply["usage"], seconds=reply["wall_seconds"], answered=answered,
                      effort=reply["attestation"]["requested"]["reasoning"],
                      repair=bool(args.repair_from),
                      example=args.example or args.cli is Guidance.GUIDED
                      or (args.transfer is Guidance.GUIDED and stage.name == "failed_ids"),
                      accepted=answered and grade(stage, expected))
        partial = stage / "result.tmp"
        partial.write_text(json.dumps(result, indent=2))
        partial.rename(stage / "result.json")
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
