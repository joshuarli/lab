"""Offline controls for lab operations. No author and no inference endpoint."""

import json
import os
from pathlib import Path
import subprocess

import pytest

from xsh_cli import Task, prepare_cli
from xsh_port import grade, verify_track


SAVE = r'''let path = fp"{args[0]}"
path.parent().mkdir(parents: true)?
let value = json.decode(args[1])?
path.write_atomic(json.encode(value, pretty: true, ensure_ascii: true)? + "\n")?
'''
PUBLISH = '''let source = fp"{args[0]}"
let dest = fp"{args[1]}"
let parent = dest.parent()
let pid = process.current_pid()?
let tmp = fp"{parent}/.link-{pid}"
tmp.symlink(to: source.resolve()?)?
defer tmp.remove()
tmp.rename(to: dest, overwrite: true)?
'''
DEADLINE = '''let logs = fp"{args[0]}"
let child = spawn process.command_argv(args[1], args[1..], stdin: b"", stdout: logs / "check.out",
  stderr: logs / "check.err", new_session: true)?
if let done = process.wait_timeout([child], 1s)? {
  let code = done.status.exit_code()?
  print (if code == 0 { "pass" } else { "fail" })
  exit code
}
child.cancel(signal: "TERM", kill_after: 250ms)
print "timeout"
exit 124
'''


@pytest.fixture(scope="module")
def driver(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if "CODEMODE_ROOT" not in os.environ:
        pytest.skip("requires the pinned Code Mode image")
    xsh = Path(os.environ["CODEMODE_ROOT"])
    command = xsh / "bench/codemode/codemode"
    verify_track(command, tmp_path_factory.mktemp("track") / "api", (xsh / "docs/agent-context.md").read_text())
    return command


@pytest.mark.parametrize(("task", "good", "bad", "broken"), [
    (Task.SAVE, SAVE, SAVE.replace(".write_atomic(", ".write("), [3]),
    (Task.PUBLISH, PUBLISH, PUBLISH.replace("defer tmp.remove()", ""), [4]),
    (Task.DEADLINE, DEADLINE, DEADLINE.replace("new_session: true", "same_group: true"), [3]),
])
def test_operation_controls(driver: Path, tmp_path: Path, task: Task, good: str, bad: str, broken: list[int]) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, task)
    for source, failures in ((good, []), (bad, broken)):
        (stage / "solution.xsh").write_text(source)
        subprocess.run([driver, "module", stage], check=True)
        execution = json.loads((stage / "execution.json").read_text())
        assert execution["exit"] == 0 and not execution["stderr"], execution["stderr"]
        actual = [json.loads(line) for line in execution["stdout"].splitlines()]
        mismatches = [i for i, (left, right) in enumerate(zip(expected, actual, strict=True)) if left != right]
        assert mismatches == failures, (actual, expected)
        assert grade(stage, expected) == (not failures)
        if failures and task == Task.DEADLINE:
            assert actual[3]["running"] and not expected[3]["running"]
    if task == Task.DEADLINE:
        (stage / "solution.xsh").write_text(good.replace("[child], 1s", "[child], 200ms"))
        subprocess.run([driver, "module", stage], check=True)
        execution = json.loads((stage / "execution.json").read_text())
        actual = [json.loads(line) for line in execution["stdout"].splitlines()]
        assert actual[3] == expected[3] | {"deadline": False}
        assert not grade(stage, expected)
