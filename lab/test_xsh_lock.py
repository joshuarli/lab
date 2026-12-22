"""Check Buildlib edits with a disposable two-file workspace and immutable dependencies."""

import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import subprocess

import pytest

import autonomy as runner
import guest_inference as link
from xsh_cli import LOCK_TASKS, Task, prepare_cli
from xsh_port import PAIRED, WITH_IMPORTS, grade, selected_track, verify_track


@pytest.mark.parametrize("task", LOCK_TASKS)
def test_lock_requires_imports(task: Task, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CODEMODE_MODULE_REVISION", PAIRED.module_revision)
    monkeypatch.setenv("CODEMODE_HARNESS_REVISION", PAIRED.harness)
    with pytest.raises(ValueError, match="imports harness"):
        asyncio.run(runner.queue(tmp_path / "out", [task], runner.Aid.NONE))
    monkeypatch.setenv("CODEMODE_HARNESS_REVISION", WITH_IMPORTS.harness)
    assert selected_track() == WITH_IMPORTS
    with pytest.raises(ValueError, match="--aid none"):
        asyncio.run(runner.queue(tmp_path / "out", [task], runner.Aid.BOTH))
    assert not (tmp_path / "out").exists()


def prepare(tmp_path: Path, task: Task) -> tuple[Path, Path, list[object]]:
    if not all(key in os.environ for key in ("CODEMODE_ROOT", "BUILDLIB_VM")) or selected_track() != WITH_IMPORTS:
        pytest.skip("requires the read-only imports harness and Buildlib history")
    root = Path(os.environ["CODEMODE_ROOT"])
    driver = root / "bench/codemode/codemode"
    guide = (root / "docs/agent-context.md").read_text()
    api = verify_track(driver, tmp_path / "api", guide)
    [(stage, expected)] = prepare_cli(tmp_path, guide, api, True, task)
    assert (stage / "input.json").stat().st_size < 131072
    return driver, stage, expected


REGRESSION = '''
test test_mold_lock { |ctx|
  let name = "mold-3.0-x86_64-linux-musl.tar.gz"
  let pin = {name, size: 1, sha256: ["a" for _ in range(64)].join("")}
  let entry = {repository: "joshuarli/mold", product: "mold", version: "3.0", tag: "v3", assets: {[LINUX]: pin}}
  let path = write_doc(ctx, "old", json.encode({schema: 1, tools: {mold: entry}})?)?
  assert tool_cache.installation_asset(path, "mold", LINUX)?.name == name
}
'''
ORIGINAL = "if name != expected {"
FIX = '''let legacy = spec.layout == Mold and name == expected.byte_slice(0, expected.byte_len() - 2) + "gz"
    if name != expected and !legacy {'''


def test_mold_judge(tmp_path: Path) -> None:
    driver, stage, expected = prepare(tmp_path, Task.MOLD)
    parent, tests = json.loads((stage / "parent.xsh").read_text())
    assert parent.count(ORIGINAL) == 1
    fixed = parent.replace(ORIGINAL, FIX)
    assert len(expected) == 19

    def run(source: str, suite: str = tests + REGRESSION) -> dict:
        (stage / "solution.xsh").write_bytes(link.pair_source(source.encode(), suite.encode()))
        subprocess.run([driver, "module", stage], check=True)
        return json.loads((stage / "execution.json").read_text())

    result = run(fixed)
    assert grade(stage, expected), (result["exit"], result["stderr"], result["stdout"])
    assert run(parent)["exit"] == 1
    assert run(fixed.replace("spec.layout == Mold and ", ""))["exit"] == 1
    assert run(fixed.replace('expected.byte_slice(0, expected.byte_len() - 2) + "gz"',
                             'expected.replace(".tar.xz", with: ".tar.gz")'))["exit"] == 1
    assert run(fixed, "\n" + tests + REGRESSION)["exit"] == 1
    weak = run(fixed, tests + "\ntest test_mold_lock { assert true }\n")
    assert weak["exit"] == 0 and weak["stdout"].endswith('"passed"\n"passed"\n')
    assert not grade(stage, expected)


RELOCK_TEST = r'''
test test_relock { |ctx|
  let path = fp"{ctx.temp_root}/old.json"
  path.write("{\"schema\":1,\"tools\":{\"rg\":null}}")
  let pin = tool_lock.Pin(name: "rg-aarch64-apple-darwin.tar.xz", size: 3, sha256: DIGEST_A)
  let entry = tool_lock.LockedEntry(repository: "laputa-systems/rg", product: "rg", tag: "new", version: "",
                                    assets: {[DARWIN]: pin})
  tool_lock.write_lock(path, "rg", entry)?
  assert tool_cache.validated_entries(path)?.get("rg")?.require(tool_lock.LockedEntry)? == entry
}
'''
OLD_WRITER = '''  var entries: Map[Any] = if destination.exists()? { tool_cache.validated_entries(destination)? } else { {} }
  entries = entries.set(tool, entry)
  let document: Map[Any] = {schema: 1, tools: entries}'''
NEW_WRITER = "  let document = tool_cache.updated_lock(destination, tool, entry)?"


def test_relock_judge(tmp_path: Path) -> None:
    driver, stage, expected = prepare(tmp_path, Task.RELOCK)
    parent, tests = json.loads((stage / "parent.xsh").read_text())
    assert "tool_lock.write_lock(" in (stage / "install.xsh").read_text()
    fixed = parent.replace(OLD_WRITER, NEW_WRITER).replace("  let _ = tool_cache.validated_entries(destination)?\n", "")

    def run(source: str) -> dict:
        (stage / "solution.xsh").write_bytes(link.pair_source(source.encode(), (tests + RELOCK_TEST).encode()))
        subprocess.run([driver, "module", stage], check=True)
        return json.loads((stage / "execution.json").read_text())

    result = run(fixed)
    assert grade(stage, expected), (result["exit"], result["stderr"], result["stdout"])
    assert run(parent)["exit"] == 1
    assert run(fixed.replace(NEW_WRITER, '  destination.write("")\n' + NEW_WRITER))["exit"] == 1
    assert run(fixed.replace(NEW_WRITER, '  let document = {schema: 1, tools: {[tool]: entry}}'))["exit"] == 1


@pytest.mark.parametrize(("task", "original", "fix", "regression", "start"), [
    (Task.MOLD, ORIGINAL, FIX, REGRESSION, 199),
    (Task.RELOCK, OLD_WRITER, NEW_WRITER, RELOCK_TEST, 177),
])
def test_lock_guest(task: Task, original: str, fix: str, regression: str, start: int,
                    tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if "FX_GUEST_BIN" not in os.environ:
        pytest.skip("requires the arm64 FX guest")
    _, prepared, _ = prepare(tmp_path, task)
    stem = LOCK_TASKS[task]
    dependency = "tool_lock" if task is Task.MOLD else "tool_cache"
    parent = (prepared / "parent.xsh").read_bytes()
    module, tests = json.loads(parent)
    tail = tests[-170:]
    probe = ('test "$XSH_MODULE_PATH" = /modules && test ! -w /modules && '
             f'test -r /modules/{dependency}.xsh && test ! -w /modules/{dependency}.xsh && '
             'test -r /modules/tool_install.xsh && test ! -e /modules/independent_test.xsh && printf IMPORT-READY')
    steps = [
        ("shell", dict(action="run", command=probe)),
        ("read_file", dict(path=f"{stem}.xsh", start_line=start, line_count=16)),
        ("edit_file", dict(path=f"{stem}.xsh", old_string=original, new_string=fix)),
        ("read_file", dict(path=f"{stem}_test.xsh", start_line=tests.count("\n") - 14, line_count=15)),
        ("edit_file", dict(path=f"{stem}_test.xsh", old_string=tail, new_string=tail + regression)),
        ("shell", dict(action="run", command=f"xsht check {stem}.xsh {stem}_test.xsh")),
    ]
    snapshots = []

    async def stream(body: bytes, call: link.Call):
        n = len(snapshots)
        snapshots.append(call.snapshot)
        if n == 1:
            last = json.loads(body)["messages"][-1]["content"]
            result = json.loads(last)
            assert result["exit_code"] == 0 and "IMPORT-READY" in result["output_delta"]
        if n == len(steps):
            assert call.shells[-1] == link.Shell(link.Command.CHECK, 0)
        for event in runner.scripted_reply(n, steps[n] if n < len(steps) else None, link.INT4):
            yield event

    @asynccontextmanager
    async def scripted(*args):
        yield link.Author(link.INT4, stream)

    monkeypatch.setattr(runner, "serving", scripted)
    root = tmp_path / "queue"
    asyncio.run(runner.queue(root, [task], runner.Aid.NONE, int4=tmp_path / "unused"))
    stage = root / task
    fixed = module.replace(original, fix).encode()
    halfway = link.pair_source(fixed, tests.encode())
    final = link.pair_source(fixed, (tests + regression).encode())
    assert snapshots == [parent, parent, parent, halfway, halfway, final, final]
    assert (stage / "solution.xsh").read_bytes() == final
    payload = stage / "payload/modules"
    inputs = json.loads((stage / "input.json").read_text())
    assert {p.name: p.read_text() for p in payload.iterdir()} == inputs["files"]
    patch = (stage / "proposal.patch").read_text()
    assert [row for row in patch.splitlines() if row.startswith("+++ ")] == [
        f"+++ b/src/buildlib/xsh/{stem}.xsh", f"+++ b/src/buildlib/xsh/{stem}_test.xsh"]
    result = json.loads((stage / "result.json").read_text())
    assert [edit["accepted"] for edit in result["edits"]] == [False, True]
    assert result["accepted"] and not (stage / "guest.cpio").exists()
