"""Confirm both sides of each historical edit in offline Code Mode."""

import json
import os
from pathlib import Path
import subprocess

import pytest

from xsh_cli import Task, prepare_cli
from xsh_history import CAPTURE, CHANGES, LOGS, Change
from xsh_port import grade, verify_track


@pytest.fixture(scope="module")
def driver(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if "CODEMODE_ROOT" not in os.environ or "BUILDLIB_VM" not in os.environ:
        pytest.skip("requires the pinned XSH toolchain and local Buildlib history")
    xsh = Path(os.environ["CODEMODE_ROOT"])
    command = xsh / "bench/codemode/codemode"
    verify_track(command, tmp_path_factory.mktemp("toolchain") / "api", (xsh / "docs/agent-context.md").read_text())
    return command


@pytest.mark.parametrize(("change", "failures"), [(LOGS, [4, 5, 6, 7, 8]), (CHANGES, [2, 3, 4, 6]), (CAPTURE, [1, 2, 3])])
def test_historical_verdict(driver: Path, tmp_path: Path, change: Change, failures: list[int]) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, Task(change.entry))
    before = change.module(fixed=False)
    after = change.module(fixed=True)
    prompt = (stage / "prompt.md").read_text()
    assert before in prompt and after not in prompt
    for source, broken in ((before, failures), (after, [])):
        (stage / "solution.xsh").write_text(source)
        subprocess.run([driver, "module", stage], check=True)
        record = json.loads((stage / "execution.json").read_text())
        assert record["exit"] == 0 and not record["stderr"], record["stderr"]
        observed = [json.loads(line) for line in record["stdout"].splitlines()]
        mismatches = [i for i, (a, b) in enumerate(zip(observed, expected, strict=True)) if a != b]
        assert mismatches == broken, (observed, expected)
        assert grade(stage, expected) == (not broken)
