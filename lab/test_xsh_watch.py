"""Check a bounded pair of edits against a consumer, original tests and an ignored-count mutation."""

import asyncio
import base64
from contextlib import asynccontextmanager
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess

import pytest

import autonomy as runner
import guest_inference as link
from xsh_cli import Task, prepare_cli, submission
from xsh_port import BINDING, CONTROL, PAIRED, grade, replay, selected_track, verify_track


def test_watch_requires_paired_harness(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CODEMODE_MODULE_REVISION", BINDING.module_revision)
    monkeypatch.delenv("CODEMODE_HARNESS_REVISION", raising=False)
    assert selected_track() == BINDING
    stage = tmp_path / "out"
    with pytest.raises(ValueError, match="paired harness"):
        asyncio.run(runner.queue(stage, [Task.WATCH], runner.Aid.NONE))
    monkeypatch.setenv("CODEMODE_HARNESS_REVISION", CONTROL.harness)
    with pytest.raises(ValueError, match="matching harness"):
        selected_track()
    monkeypatch.setenv("CODEMODE_HARNESS_REVISION", PAIRED.harness)
    assert selected_track() == PAIRED
    with pytest.raises(ValueError, match="--tools check"):
        asyncio.run(runner.queue(stage, [Task.WATCH], runner.Aid.NONE, runner.ToolUse.DISCOVER))
    assert not stage.exists()


def test_paired_frame() -> None:
    def frame(*files: bytes) -> bytes:
        return b"ARTIFACT " + b" ".join(map(base64.b64encode, files)) + b"\r\nVM-LINKED\r\n"

    module = b"x" * 32768
    tests = ("é" * 16384).encode()
    data = frame(module, tests)
    assert submission(BytesIO(data), paired=True) == link.pair_source(module, tests)
    with pytest.raises(ValueError):
        submission(BytesIO(data))
    for bad in (frame(b"file"), frame(b"a", b"b", b"c"), frame(b"", b"a"), frame(b"a", b""),
                frame(b"x", b"\xff"), frame(b"\x00", b"y"), frame(module + b"!", tests),
                frame(module, tests + b"!"), data + data, data[:-7]):
        with pytest.raises(ValueError):
            submission(BytesIO(bad), paired=True)


def test_pair_files_in_real_guests(paired: tuple[Path, Path, list[object]], tmp_path: Path) -> None:
    if "FX_GUEST_BIN" not in os.environ:
        pytest.skip("requires the arm64 FX guest")
    host = Path(os.environ["CODEMODE_XSH"])
    kit = tmp_path / "kit"
    inputs = [Path(os.environ[key]).resolve(strict=True) for key in ("BUILDLIB_VM", "GUEST_KERNEL", "FX_GUEST_BIN")]
    subprocess.run([host, "bench/codemode/guest/prepare.xsh", "--", kit, *inputs],
                   cwd=os.environ["CODEMODE_ROOT"], check=True)
    first = b"# A".ljust(32768)
    second = b"# B".ljust(32768)
    for label, change in [
        ("limit", "true"), ("empty", ": >count.xsh"), ("oversize", "printf x >>count_test.xsh"),
        ("link", "mv count.xsh original && ln -s original count.xsh"),
    ]:
        stage = tmp_path / label
        runner.payload(stage, "Check the two files.", link.INT4)
        config = stage / "payload/pair"
        config.write_text("count")
        config.chmod(0o600)
        work = stage / "payload/work"
        (work / "count.xsh").write_bytes(first)
        (work / "count_test.xsh").write_bytes(second)
        (work / "unrelated").touch()
        calls = []

        async def script(body: bytes, call: link.Call):
            action = None
            if len(calls) == 1:
                assert call.snapshot == link.pair_source(first, second)
                command = "test ! -e unrelated && test ! -w /pair && " + change
                action = "shell", dict(action="run", command=command)
            else:
                assert len(calls) == 2 and call.shells[0].status == 0
            for chunk in runner.scripted_reply(len(calls), action, link.INT4):
                yield chunk

        status = asyncio.run(link.guest(kit, host, stage, calls, link.Author(link.INT4, script)))
        assert len(calls) == 2 and not (stage / "guest.cpio").exists()
        if label == "limit":
            assert status == 0
            assert submission(BytesIO(runner.console(stage)), paired=True) == link.pair_source(first, second)
        else:
            assert status and calls[1].snapshot == b"" and b"ARTIFACT " not in runner.console(stage)
            assert runner.returned(stage, status) == (runner.Outcome.NO_ARTIFACT, None)

    invalid = tmp_path / "invalid"
    runner.payload(invalid, "Unused", link.INT4)
    work = invalid / "payload/work"
    (work / "calc.xsh").write_bytes(first)
    (work / "calc_test.xsh").symlink_to("calc.xsh")
    for name in ("../extra", "a b", "solution", "Calc", "calc"):
        (invalid / "payload/pair").write_text(name)
        result = subprocess.run([host, kit / "boot.xsh", "--", "unused"], cwd=invalid, timeout=5,
                                capture_output=True)
        assert result.returncode == 2 and not (invalid / "guest.cpio").exists()


@pytest.fixture
def paired(tmp_path: Path) -> tuple[Path, Path, list[object]]:
    if not all(key in os.environ for key in ("CODEMODE_ROOT", "BUILDLIB_VM", "LAPUTA_ROOT")):
        pytest.skip("requires the offline Buildlib and Laputa fixture checkouts")
    if selected_track() != PAIRED:
        pytest.skip("requires the paired harness")
    root = Path(os.environ["CODEMODE_ROOT"])
    driver = root / "bench/codemode/codemode"
    guide = (root / "docs/agent-context.md").read_text()
    signatures = verify_track(driver, tmp_path / "api", guide)
    [(stage, expected)] = prepare_cli(tmp_path, guide, signatures, True, Task.WATCH)
    return driver, stage, expected


COUNT = r'''  if let wanted = console_lines {
    guard wanted > 0 else { fail "expected a positive line count" }
    var remaining = wanted
    var tail = b""
    var status: Status? = null
    loop {
      let console = scan_log(guest.console_log, console_at, overlap, ready, failures)?
      let qemu = scan_log(guest.qemu_log, qemu_at, overlap, ready, failures)?
      qemu_at = qemu.offset
      while console_at < console.offset {
        let amount = if console.offset - console_at > scan_chunk { scan_chunk } else { console.offset - console_at }
        let data = bytes.read_at(guest.console_log, console_at, amount)?
        let lines = bytes.concat([tail, data]).split(b"\n")
        for line in lines[..lines.len() - 1] {
          if line.trim() == bytes.from_text(ready) { remaining -= 1 }
        }
        tail = lines[-1]
        console_at += amount
      }
      let now = time.monotonic()?
      return {elapsed_ms: (now - from) / 1000000, exited: status} when remaining <= 0
      if let code = status { return Err(VmError.Exited("watch", code)) }
      return Err(VmError.Deadline("watch")) when now >= deadline
      if let done = process.wait_timeout([guest.handle], timeout: time.millis(poll_ms))? {
        status = done.status
      }
    }
  }
'''

TEST = r'''
test test_watch_console_lines { |ctx|
  let guest = launch(ctx, ["print", "bound", "exit", "3"])?
  defer vm.stop(guest)
  let start = time.monotonic()?
  match vm.watch(guest, "bound", [], start, start + 2 * SECOND, console_lines: 2) {
    Err(vm.VmError.Exited {status}) => assert status.exit_code()? == 3
    else => fail "one occurrence is insufficient"
  }
}
'''


def control(stage: Path) -> tuple[str, str]:
    data = json.loads((stage / "input.json").read_text())
    mark = "  var qemu_at = 0\n"
    assert data["legacy"].count(mark) == 1
    return data["legacy"].replace(mark, mark + COUNT), data["tests"] + TEST


def test_watch_judge(paired: tuple[Path, Path, list[object]]) -> None:
    driver, stage, expected = paired
    fixed, tests = control(stage)
    data = json.loads((stage / "input.json").read_text())
    assert len(expected) == 16 and "test_count_ignores_partial" not in (stage / "prompt.md").read_text()

    def run(module: str, code: str) -> dict:
        (stage / "solution.xsh").write_bytes(link.pair_source(module.encode(), code.encode()))
        subprocess.run([driver, "module", stage], check=True)
        return json.loads((stage / "execution.json").read_text())

    result = run(fixed, tests)
    assert grade(stage, expected), (result["exit"], result["stderr"], result["stdout"])
    assert run(data["legacy"], tests)["exit"] == 1
    assert not grade(stage, expected)
    assert run(fixed, tests.replace("use vm", "use vm\n"))["exit"] != 0
    weak = run(fixed, data["tests"] + "\ntest test_watch_console_lines { assert true }\n")
    assert weak["exit"] == 0 and weak["stdout"].endswith('"passed"\n"passed"\n')
    assert not grade(stage, expected)


def test_guest_compaction(paired: tuple[Path, Path, list[object]], tmp_path: Path,
                          monkeypatch: pytest.MonkeyPatch) -> None:
    if "FX_GUEST_BIN" not in os.environ:
        pytest.skip("requires the arm64 FX guest")
    _, prepared, _ = paired
    original = (prepared / "parent.xsh").read_bytes()
    observed = []

    async def stream(body: bytes, call: link.Call):
        observed.append(call.compaction)
        n = len(observed)
        assert call.snapshot == original
        data = json.loads(body)
        action = None
        if n == 4:
            system, transcript = data["messages"]
            assert call.compaction and "tools" not in data
            assert system == dict(role="system", content=link.COMPACTION_SYSTEM)
            assert transcript["content"].startswith("[Turn in progress]")
        else:
            assert data["tools"] and not call.compaction
            if n < 4:
                path = "vm.xsh" if n % 2 else "vm_test.xsh"
                action = "read_file", dict(path=path, start_line=n, line_count=480)
        call.output = 127
        call.prompt_tokens = [13100, 18100, 27600, 22000, 8400][n - 1]
        for event in runner.scripted_reply(n, action, link.INT4):
            chunk = json.loads(event[6:])
            if chunk["choices"][0]["finish_reason"]:
                chunk["usage"] = dict(prompt_tokens=call.prompt_tokens, completion_tokens=call.output,
                                      total_tokens=call.prompt_tokens + call.output)
            yield b"data: " + json.dumps(chunk).encode() + b"\n"

    @asynccontextmanager
    async def scripted(*args):
        yield link.Author(link.INT4, stream)

    monkeypatch.setattr(runner, "serving", scripted)
    root = tmp_path / "compact"
    asyncio.run(runner.queue(root, [Task.WATCH], runner.Aid.NONE, int4=tmp_path / "unused"))
    result = json.loads((root / Task.WATCH / "result.json").read_text())
    assert observed == [False, False, False, True, False]
    assert [call["compaction"] for call in result["calls"]] == observed
    assert result["outcome"] == "submitted" and not result["accepted"]


def test_scripted_watch(paired: tuple[Path, Path, list[object]], tmp_path: Path,
                        monkeypatch: pytest.MonkeyPatch) -> None:
    if "FX_GUEST_BIN" not in os.environ:
        pytest.skip("requires the arm64 FX guest")
    _, prepared, _ = paired
    original = (prepared / "parent.xsh").read_bytes()
    module, tests = json.loads(original)
    fixed, appended = control(prepared)
    first = module.index("export proc watch(")
    last = "  var qemu_at = 0\n"
    old = module[first:module.index(last) + len(last)]
    new = fixed[first:fixed.index(last) + len(last)] + COUNT
    tail = tests[-200:]
    commands = [
        ("read_file", dict(path="vm.xsh", start_line=421, line_count=16)),
        ("edit_file", dict(path="vm.xsh", old_string=old, new_string=new)),
        ("read_file", dict(path="vm_test.xsh", start_line=tests.count("\n") - 16, line_count=17)),
        ("edit_file", dict(path="vm_test.xsh", old_string=tail, new_string=tail + TEST)),
        ("shell", dict(action="run", command="xsht check vm.xsh vm_test.xsh")),
    ]
    snapshots = []

    async def script(body: bytes, call: link.Call):
        n = len(snapshots)
        snapshots.append(call.snapshot)
        if n == 0:
            assert json.loads(body)["messages"][-1]["content"] == (prepared / "prompt.md").read_text().rstrip("\n")
        if n == len(commands):
            assert call.shells == (link.Shell(link.Command.CHECK, 0),)
        for chunk in runner.scripted_reply(n, commands[n] if n < len(commands) else None, link.INT4):
            yield chunk

    @asynccontextmanager
    async def scripted(*args):
        yield link.Author(link.INT4, script)

    monkeypatch.setattr(runner, "serving", scripted)
    root = tmp_path / "pair"
    asyncio.run(runner.queue(root, [Task.WATCH], runner.Aid.NONE, int4=tmp_path / "archive"))
    stage = root / Task.WATCH
    halfway = link.pair_source(fixed.encode(), tests.encode())
    final = link.pair_source(fixed.encode(), appended.encode())
    assert snapshots == [original, original, halfway, halfway, final, final]
    assert (stage / "solution.xsh").read_bytes() == final
    result = json.loads((stage / "result.json").read_text())
    staged = (stage / "payload/work/task.md").read_bytes()
    assert result["prompt_sha256"] == hashlib.sha256(staged).hexdigest()
    assert result["fx_prompt_sha256"] == hashlib.sha256(staged.rstrip(b"\n")).hexdigest()
    assert [edit["accepted"] for edit in result["edits"]] == [False, True]
    assert result["accepted"] and not result["first_observed_pass"]
    patch = (stage / "proposal.patch").read_bytes()
    assert result["proposal_sha256"] == hashlib.sha256(patch).hexdigest()
    assert [row for row in patch.splitlines() if row.startswith(b"+++ ")] == [
        b"+++ b/src/buildlib/xsh/vm.xsh", b"+++ b/src/buildlib/xsh/vm_test.xsh"]
    assert not (stage / "guest.cpio").exists()
    with (stage / "console.log").open("rb") as stream:
        assert replay(tmp_path / "replay", Path(os.environ["CODEMODE_ROOT"]), Task.WATCH, stream)
    asyncio.run(runner.review(root))
