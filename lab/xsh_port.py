"""Grade stateless XSH ports and maintenance edits in offline Code Mode."""

import argparse
from dataclasses import dataclass
import hashlib
import inspect
from itertools import product
import json
from pathlib import Path
import subprocess

import telemetry

GUIDE = "047e0ddece6a8bd2c344f33f9743fa55838175bca24d802025497a4909ef324f"
DOC_RULE = "\nUse ##! for module documentation, ## immediately before an export, and ordinary # comments for private helpers.\n"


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
    if hashlib.sha256(source.encode()).hexdigest() != task.digest or hashlib.sha256(guide.encode()).hexdigest() != GUIDE:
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
    if hashlib.sha256(guide.encode()).hexdigest() != GUIDE:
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


def grade(stage: Path, expected: list[object]) -> bool:
    ran = json.loads((stage / "execution.json").read_text())
    if ran["timed_out"] or ran["exit"] != 0 or ran["stderr"]:
        return False
    try:
        actual = [json.loads(line) for line in ran["stdout"].splitlines()]
    except ValueError:
        return False
    return json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Example: python3 lab/xsh_port.py .work/ports-a --xsh ../xsh --model MODEL. "
        "Ctrl-C stops the run. Use a fresh output directory for each run."))
    parser.add_argument("out", type=Path, help="new private output directory")
    parser.add_argument("--xsh", type=Path, required=True, help="XSH checkout with the Code Mode module command")
    parser.add_argument("--model", required=True, help="exact loopback oMLX model ID")
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument("--repair-from", type=Path, help="low-effort first-pass run with static failures for this model")
    variant.add_argument("--off", action="store_true", help="request disabled thinking on the first pass")
    variant.add_argument("--example", action="store_true", help="append the checked conversion example at low effort")
    variant.add_argument("--maintenance", nargs="?", const="base", choices=("base", "doc-rule"),
                         help="run the reduced historical defect with optional comment guidance")
    args = parser.parse_args()
    driver = args.xsh / "bench/codemode/codemode"
    guide = (args.xsh / "docs/agent-context.md").read_text()
    if args.out.exists():
        parser.error("choose a fresh output directory")
    args.out.mkdir(mode=0o700)
    if args.maintenance:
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
            if request["model"] != args.model or first["accepted"] or request["reasoning"] != "low" or (
                (previous / "prompt.md").read_bytes() != (stage / "prompt.md").read_bytes()
            ):
                raise ValueError("expected a failed first attempt with the same model and prompt")
            feedback = subprocess.run([driver, "module-feedback", previous], stdout=subprocess.PIPE, check=True)
            (stage / "prompt.md").write_bytes(feedback.stdout)
        subprocess.run([driver, "module", stage, args.model, *(["--off"] if args.off else [])], check=True)
        reply = json.loads((stage / "reply.json").read_text())
        answered = (stage / "solution.xsh").exists()
        result = dict(model=args.model, task=stage.name, guide=GUIDE, maintenance=args.maintenance,
                      prompt=hashlib.sha256((stage / "prompt.md").read_bytes()).hexdigest(),
                      usage=reply["usage"], seconds=reply["wall_seconds"], answered=answered,
                      effort=reply["attestation"]["requested"]["reasoning"],
                      repair=bool(args.repair_from), example=args.example, accepted=answered and grade(stage, expected))
        partial = stage / "result.tmp"
        partial.write_text(json.dumps(result, indent=2))
        partial.rename(stage / "result.json")
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
