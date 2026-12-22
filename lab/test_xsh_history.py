"""Confirm both sides of each historical edit in offline Code Mode."""

import json
import os
from pathlib import Path
import subprocess

import pytest

from xsh.buildlib_reference import REVISION
from xsh_cli import Task, prepare_cli
from xsh_history import (CAPTURE, CAUSES_FILE, CHANGES, DOCUMENT, FLEET_BASE, GRAPH, IMAGE_FILE, JSON_FILE,
                         LOCK_TEXT_FILE, LOGS, REPLY, REQUIRED, SETTLE_FILE, SETTLE_FIX, TARGETS_FILE,
                         Change, buildlib_file)
from xsh_port import grade, verify_track


@pytest.fixture(scope="module")
def driver(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if "CODEMODE_ROOT" not in os.environ or "BUILDLIB_VM" not in os.environ:
        pytest.skip("requires the pinned XSH toolchain and local Buildlib history")
    xsh = Path(os.environ["CODEMODE_ROOT"])
    command = xsh / "bench/codemode/codemode"
    verify_track(command, tmp_path_factory.mktemp("toolchain") / "api", (xsh / "docs/agent-context.md").read_text())
    return command


def assert_verdict(driver: Path, stage: Path, expected: list[object], source: str, broken: list[int]) -> None:
    (stage / "solution.xsh").write_text(source)
    subprocess.run([driver, "module", stage], check=True)
    record = json.loads((stage / "execution.json").read_text())
    assert record["exit"] == 0 and not record["stderr"], record["stderr"]
    observed = [json.loads(line) for line in record["stdout"].removesuffix("\n").split("\n")]
    mismatches = [i for i, (a, b) in enumerate(zip(observed, expected, strict=True)) if a != b]
    assert mismatches == broken, (observed, expected)
    assert grade(stage, expected) == (not broken)


def test_quoted_diagnostics(driver: Path, tmp_path: Path) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "public guide", "", True, Task.QUOTED)
    parent = buildlib_file(FLEET_BASE, TARGETS_FILE)
    assert len(expected) == 267 and expected[7][0] == "'\\x07'"
    assert buildlib_file(FLEET_BASE, LOCK_TEXT_FILE) in (stage / "prompt.md").read_text()
    bad = [n for n in range(256) if not chr(n).isprintable() and n not in (9, 10, 13)]
    bad.extend(range(261, 267))
    assert_verdict(driver, stage, expected, parent, bad)
    escaped = r'''  let digits = "0123456789abcdef"
  var parts: List[Str] = []
  for letter in escaped {
    let n = letter.ord() ?? 0
    if n < 32 or (n >= 127 and n <= 160) or n == 173 {
      parts += ["\\x" + digits[n / 16..n / 16 + 1] + digits[n % 16..n % 16 + 1]]
    } else {
      parts += [letter]
    }
  }
  quote + parts.join(separator: "").replace'''
    fixed = parent.replace("  quote + escaped.replace", escaped)
    assert_verdict(driver, stage, expected, fixed, [])
    assert_verdict(driver, stage, expected, fixed.replace("n == 173", "n == 7"), [173, 264, 266])


def test_lock_numbers(driver: Path, tmp_path: Path) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "public guide", "", True, Task.NUMBERS)
    parent = buildlib_file(FLEET_BASE, LOCK_TEXT_FILE)
    assert len(expected) == 69 and expected[0] == ["invalid JSON: Extra data: line 1 column 2 (char 1)"] * 2
    assert buildlib_file(FLEET_BASE, "locks.xsh") in (stage / "prompt.md").read_text()
    nested = [i for base in (24, 36, 48) for i in range(base + 9, base + 12)]
    assert_verdict(driver, stage, expected, parent, [*range(24), *nested, 68])
    fixed = parent.replace("  let problem = match kind", r'''  let delimiter = if rx"^[ \t\r\n]*-?[0-9]".matches(text) {
    "Extra data"
  } else { "Expecting ',' delimiter" }
  let problem = match kind''').replace('message: "Expecting \',\' delimiter"', 'message: delimiter')
    assert_verdict(driver, stage, expected, fixed, [9, 10, 11, 21, 22, 23, *nested])
    assert_verdict(driver, stage, expected, fixed.replace(r"[^\r\n]?$", r"[\s\S]?$"), [])


def test_python_json_rendering(driver: Path, tmp_path: Path) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "public guide", "", True, Task.JSON)
    parent = buildlib_file(FLEET_BASE, JSON_FILE)
    assert len(expected) == 75
    assert (stage / "prompt.md").read_text().endswith(buildlib_file(FLEET_BASE, IMAGE_FILE) + parent)
    assert_verdict(driver, stage, expected, parent, [*range(16, 24), 68, 69, 71, 72, 73])
    control = r'''number is Float => {
      let raw = json.encode(number)?
      let single = rx"^(-?)0\.0000([1-9])$".replace(raw, with: r"""${1}${2}e-05""")
      let many = rx"^(-?)0\.0000([1-9])([0-9]+)$".replace(single, with: r"""${1}${2}.${3}e-05""")
      Ok(rx"e([+-])([0-9])$".replace(many, with: r"""e${1}0${2}"""))
    }'''
    row = next(line.strip() for line in parent.splitlines() if "number is Float =>" in line)
    assert_verdict(driver, stage, expected, parent.replace(row, control), [])


@pytest.mark.parametrize(("change", "failures"), [
    (LOGS, [4, 5, 6, 7, 8]), (CHANGES, [2, 3, 4, 6]), (CAPTURE, [1, 2, 3]), (GRAPH, list(range(3, 13))),
    (REQUIRED, [1, 2, 3]), (DOCUMENT, [5, 6, 7, 8, 9]), (REPLY, [3, 4, 5, 6, 7]),
])
def test_historical_verdict(driver: Path, tmp_path: Path, change: Change, failures: list[int]) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, Task(change.entry))
    before = change.module(fixed=False)
    after = change.module(fixed=True)
    prompt = (stage / "prompt.md").read_text()
    assert before in prompt and after not in prompt
    assert_verdict(driver, stage, expected, before, failures)
    assert_verdict(driver, stage, expected, after, [])


def test_settlement_contract(driver: Path, tmp_path: Path) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "public guide", "", True, Task.SETTLE)
    original = buildlib_file(SETTLE_FIX + "^", SETTLE_FILE)
    fixed = buildlib_file(SETTLE_FIX, SETTLE_FILE)
    prompt = (stage / "prompt.md").read_text()
    assert len(expected) == 11 and prompt.endswith(original) and fixed not in prompt
    assert original == (stage / "parent.xsh").read_text()
    assert "Step.Probe" not in prompt and "test_outcomes_keep_states" not in prompt
    (stage / "solution.xsh").write_text(original)
    subprocess.run([driver, "module", stage], check=True)
    record = json.loads((stage / "execution.json").read_text())
    assert not record["timed_out"] and record["exit"] and "check.unknown-type" in record["stderr"]
    assert not grade(stage, expected)
    assert_verdict(driver, stage, expected, fixed, [])
    assert_verdict(driver, stage, expected, fixed.replace("cause: failure)", "cause: null)"), [6, 7, 8, 9])
    execute = "match execute(name, tasks.get(name)?)"
    repeated = fixed.replace(execute, "let _ = execute(name, tasks.get(name)?)\n    " + execute)
    assert_verdict(driver, stage, expected, repeated, list(range(2, 10)))


CAUSES = """
test test_settle_preserves_typed_causes {
  let needs: Map[List[Str]] = {probe: [], apply: [], occupied: [], ready: [], later: ["probe"]}
  let tasks: Map[check_graph.Task] = {
    probe: task(broken), apply: task(absent), occupied: task(conflicting),
    ready: task(satisfied), later: task(satisfied),
  }
  let graph = check_graph.prepare(needs.keys(), needs, needs.keys())?
  for jobs in [1, 3] {
    let result = check_graph.settle(graph, tasks, jobs)?
    assert result.outcomes == check_graph.reconcile(graph, tasks, jobs)?
    assert result.causes.len() == 2
    let first = result.causes.get("probe")?
    let second = result.causes.get("apply")?
    assert first is TaskError.Probe {..}
    assert second is TaskError.Forbidden {..}
    assert first.message == "bad probe"
    assert second.message == "apply must not be applied"
  }
}
"""


def test_causes_contract(driver: Path, tmp_path: Path) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "guide", "", True, Task.CAUSES)
    tests = buildlib_file(FLEET_BASE, CAUSES_FILE)
    module = buildlib_file(FLEET_BASE, SETTLE_FILE)
    prompt = (stage / "prompt.md").read_text()
    assert prompt.endswith(module + tests) and CAUSES not in prompt
    assert "error.failure(failure.message)" not in prompt
    assert_verdict(driver, stage, expected, tests + CAUSES, [])
    weak = CAUSES.replace("    assert first is TaskError.Probe {..}\n", "").replace(
        "    assert second is TaskError.Forbidden {..}\n", "")
    assert_verdict(driver, stage, expected, tests + weak, [2])


TARGET = """##! Buildlib target control.

## Return a triple for the supplied host.
export proc native_target(system: Str, machine: Str) -> Result[Str, Error] {
  let os = system.lower()
  let cpu = machine.lower()
  if cpu in ["arm64", "aarch64"] {
    if os == "linux" { return Ok("aarch64-unknown-linux-musl") }
    if os == "darwin" { return Ok("aarch64-apple-darwin") }
  }
  if os == "linux" and cpu in ["amd64", "x86_64"] {
    return Ok("x86_64-unknown-linux-musl")
  }
  let supported = "['aarch64-apple-darwin', 'aarch64-unknown-linux-musl', 'x86_64-unknown-linux-musl']"
  Err(error.failure(f"no target for host {system} {machine}; supported: {supported}"))
}
"""
ASSETS = r'''##! Buildlib release control.

## Select the flat asset inventory.
export proc checksum_assets(directory: Path, name: Str) -> Result[List[Str], Error] {
  var names: List[Str] = []
  for child in fs.children(directory)? {
    let file = child.name
    if file == name { continue }
    if child.kind != "file" or "\n" in file or "\\" in file {
      return Err(error.failure("invalid asset"))
    }
    names += [file]
  }
  Ok(names |> sort())
}
'''


@pytest.mark.parametrize(("task", "good", "bad", "failures"), [
    (Task.TARGET, TARGET, TARGET.replace("machine.lower()", "machine"), [2, 3, 5]),
    (Task.ASSETS, ASSETS, ASSETS.replace('child.kind != "file"', 'child.kind == "dir"'), [4, 5]),
    (Task.ASSETS, ASSETS, ASSETS.replace("    if file == name { continue }", ""), [1, 2, 3, 9, 10, 11]),
    (Task.ASSETS, ASSETS, ASSETS.replace("  var names", '  (directory / "added").write("asset\\n")\n  var names'),
     list(range(12))),
])
def test_fleet_port(driver: Path, tmp_path: Path, task: Task, good: str, bad: str, failures: list[int]) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, task)
    assert_verdict(driver, stage, expected, good, [])
    assert_verdict(driver, stage, expected, bad, failures)


@pytest.mark.parametrize(("task", "original", "mutation", "failures"), [
    (Task.BUDGETS, "doc.schema_version != 1", "doc.schema_version < 1", [14]),
    (Task.SUMS, "0o644", "0o600", [2, 3, 4, 5, 10]),
    (Task.NATIVE, "claimed and passing and proven", "claimed and proven", [18, 19]),
])
def test_release_port(driver: Path, tmp_path: Path, task: Task, original: str, mutation: str,
                      failures: list[int]) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, task)
    if task is Task.NATIVE:
        source = subprocess.check_output(["git", "--no-replace-objects", "show",
                                          f"{REVISION}:src/buildlib/xsh/readiness.xsh"],
                                         cwd=Path(os.environ["BUILDLIB_VM"]).parent, text=True)
        lines = source.splitlines(keepends=True)
        good = "##! Pinned readiness control.\n" + lines[16] + lines[24] + "".join(lines[48:113])
    else:
        good = (Path(__file__).with_name("xsh") / f"{task}_control.xsh").read_text()
    assert good not in (stage / "prompt.md").read_text()
    assert good.count(original) == 1
    assert_verdict(driver, stage, expected, good, [])
    assert_verdict(driver, stage, expected, good.replace(original, mutation), failures)


def test_checksum_directory_guard(driver: Path, tmp_path: Path) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, Task.SUMS)
    source = (Path(__file__).with_name("xsh") / "write_sha256sums_control.xsh").read_text()
    guard = '  if (directory.is_dir() ?? false) != true { fail "invalid directory" }\n'
    guarded = source.replace("  let children =", guard + "  let children =")
    assert_verdict(driver, stage, expected, guarded, [])
    assert_verdict(driver, stage, expected, guarded.replace("(directory.is_dir() ?? false)", "directory.is_dir() ?? false"),
                   [2, 3, 4, 5, 10])


@pytest.mark.parametrize(("task", "source"), [(Task.TARGET, TARGET), (Task.ASSETS, ASSETS)])
def test_module_declarations(driver: Path, tmp_path: Path, task: Task, source: str) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, task)
    private = source[source.index("proc "):]
    for prefix, codes in [("", ["check.unknown-method"]),
                          ("export ", ["check.missing-module-doc", "check.missing-public-doc"])]:
        (stage / "solution.xsh").write_text(prefix + private)
        subprocess.run([driver, "module", stage], check=True)
        record = json.loads((stage / "execution.json").read_text())
        assert record["exit"] == 2 and not record["stdout"]
        assert all(f"err[{code}]" in record["stderr"] for code in codes), record["stderr"]
        assert not grade(stage, expected)
