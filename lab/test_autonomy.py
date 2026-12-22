import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading

import pytest

import autonomy as runner
import guest_inference as link
from xsh_cli import Task


@pytest.fixture
def request_body(monkeypatch: pytest.MonkeyPatch) -> dict:
    tools = [dict(function=dict(name=name)) for name in sorted(link.TOOLS)]
    encoded = json.dumps(tools, sort_keys=True, separators=(",", ":")).encode()
    monkeypatch.setattr(link, "SCHEMA", hashlib.sha256(encoded).hexdigest())
    return dict(model=link.MODEL, stream=True, messages=[dict(role="user", content="hello")], tools=tools)


def test_text_only_local_request(request_body: dict) -> None:
    body = request_body | dict(max_tokens=99999, temperature=0, base_url="ignored", credentials="ignored")
    body["tools"].append(dict(function=dict(name="delegate")))
    body["messages"][0]["url"] = "ignored"
    data, shells = link.request(json.dumps(body).encode())
    fixed = json.loads(data)
    assert not shells
    assert fixed["messages"] == [dict(role="user", content="hello")]
    assert fixed["max_tokens"] == 2048 and fixed["temperature"] == 1 and fixed["stream_options"]["include_usage"]
    assert [t["function"]["name"] for t in fixed["tools"]] == sorted(link.TOOLS)
    assert "base_url" not in fixed and "credentials" not in fixed
    for changed in (dict(model="other"), dict(stream=1), dict(messages=[]), dict(messages=[None]),
                    dict(tools=[]), dict(tools=[{}]), dict(messages=[dict(role="user", content=[])]),
                    dict(messages=[dict(role="assistant", tool_calls=[{}])])):
        with pytest.raises(ValueError):
            link.request(json.dumps(body | changed).encode())


def test_shell_accounting(request_body: dict) -> None:
    def shell(id: str, command: str) -> dict:
        return dict(id=id, type="function", function=dict(name="shell", arguments=json.dumps(dict(command=command))))

    messages = request_body["messages"]
    messages.extend([
        dict(role="assistant", tool_calls=[shell("a", "xsht api search:rename"), shell("b", "xsht check secret"),
                                           shell("c", "xsht api"), shell("d", "echo xsht api"), shell("e", "xsht check"),
                                           shell("f", "xsht check solution.xsh 2>&1 | head"),
                                           shell("g", "xsht check solution.xsh")]),
        dict(role="tool", tool_call_id="b", content='{"exit_code":2}'),
        dict(role="tool", tool_call_id="a", content='{"exit_code":0,"output_delta":"private"}'),
        dict(role="tool", tool_call_id="d", content='{"exit_code":false}'),
        dict(role="tool", tool_call_id="c", content="no exit data"),
        dict(role="tool", tool_call_id="g", content='{"exit_code":2}'),
        dict(role="tool", tool_call_id="f", content='{"exit_code":0}'),
    ])
    _, observed = link.request(json.dumps(request_body).encode())
    assert observed == (link.Shell(link.Command.API, 0), link.Shell(link.Command.CHECK, 2),
                        link.Shell(link.Command.API, None), link.Shell(link.Command.OTHER, None),
                        link.Shell(link.Command.CHECK, 0), link.Shell(link.Command.SOLUTION, 2))
    messages.append(dict(role="user", content="next"))
    assert link.shell_results(messages) == ()


def test_prompt_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    child = link.child

    async def stream(prompt: object) -> link.Call:
        usage = dict(completion_tokens=12, completion_tokens_details=dict(reasoning_tokens=5), prompt_tokens=prompt)
        data = "data: " + json.dumps(dict(model=link.MODEL, usage=usage)) + "\n\ndata: [DONE]\n"
        monkeypatch.setattr(link, "child", lambda *args, **kw: child(
            sys.executable, "-c", "import sys; sys.stdin.read(); print(sys.argv[1])", data, **kw))
        call = link.Call(0)
        events = [event async for event in link.completion(b"{}", call)]
        assert len(events) == 1 and call.output == 12 and call.reasoning == 5
        return call

    assert asyncio.run(stream(4312)).prompt_tokens == 4312
    assert asyncio.run(stream(None)).prompt_tokens is None
    for invalid in (-1, True, "100"):
        with pytest.raises(ValueError, match="usage"):
            asyncio.run(stream(invalid))


def test_serial_limits() -> None:
    async def trial(frame: bytes) -> None:
        reader = asyncio.StreamReader()
        reader.feed_data(frame)
        reader.feed_eof()
        calls = []

        class Writer:
            closed = False

            def close(self):
                self.closed = True

            async def wait_closed(self):
                pass

        writer = Writer()
        with pytest.raises((ValueError, asyncio.IncompleteReadError)):
            await link.exchange(reader, writer, 0, calls, link.completion)
        assert not calls and writer.closed

    for frame in (b"0 -\n", b"1048577 -\n", b"20 !\n{}", b"2 *\n{}", b"2 \n{}", b"2 -\n{}"):
        asyncio.run(trial(frame))


def test_status_delivery(tmp_path: Path) -> None:
    path = tmp_path / "console.log"
    for status, expected in [(1, runner.Outcome.FAILED), (0, runner.Outcome.NO_ARTIFACT)]:
        path.write_bytes(f"GUEST-READY\r\nFX-STATUS {status}\r\nVM-FAILED\r\n".encode())
        assert runner.returned(tmp_path, 1) == (expected, None)
        with pytest.raises((RuntimeError, ValueError)):
            runner.returned(tmp_path, 0)
    path.write_bytes(b"FX-STATUS 0\nVM-FAILED\n")
    with pytest.raises(ValueError):
        runner.returned(tmp_path, 1)


def test_pin_all_model_files(tmp_path: Path) -> None:
    for name, revision in runner.CHECKPOINTS.items():
        root = tmp_path / name
        download = root / ".cache/huggingface/download"
        download.mkdir(parents=True)
        for file in ("config.json", "weights.safetensors"):
            (root / file).touch()
            (download / f"{file}.metadata").write_text(revision + "\n")
    runner.verify_models(tmp_path)
    metadata = tmp_path / runner.DRAFT / ".cache/huggingface/download/weights.safetensors.metadata"
    metadata.write_text("other\n")
    with pytest.raises(ValueError):
        runner.verify_models(tmp_path)
    metadata.unlink()
    with pytest.raises(ValueError):
        runner.verify_models(tmp_path)


def test_pre_cancelled(tmp_path: Path) -> None:
    async def cancel() -> None:
        task = asyncio.create_task(runner.queue(tmp_path / "trial", [], runner.Aid.NONE))
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(cancel())
    assert not list(tmp_path.iterdir())


def test_cancel_between_edits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    stage = tmp_path / "ticket"
    stage.mkdir()
    (stage / "input.json").touch()
    (stage / "main.xsh").touch()
    graded = []
    release = threading.Event()

    async def cancel() -> None:
        started = asyncio.Event()
        loop = asyncio.get_running_loop()

        def judge(driver, target, expected, source):
            loop.call_soon_threadsafe(started.set)
            if release.wait(timeout=5):
                graded.append(source)
            return True

        monkeypatch.setattr(runner, "judge", judge)
        calls = [link.Call(1, b"one"), link.Call(2, b"two")]
        job = asyncio.create_task(runner.revisions(tmp_path, stage, [], calls, b"final", 3))
        await asyncio.wait_for(started.wait(), 3)
        job.cancel()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await job

    asyncio.run(cancel())
    assert graded == [b"one"] and not (stage / "proposal.patch").exists()


def test_scripted_guest(tmp_path: Path) -> None:
    if "FX_GUEST_BIN" not in os.environ:
        pytest.skip("requires Buildlib and the pinned arm64 tools")
    root = tmp_path / "scripted"
    asyncio.run(runner.queue(root, [], runner.Aid.NONE))
    report = json.loads((root / "complete.json").read_text())
    assert report["fixture"] and not report["server_start_s"]
    assert not (root / "serve.log").exists()
    assert not (root / "fixture/guest.cpio").exists()
    with pytest.raises(FileExistsError):
        asyncio.run(runner.queue(root, [], runner.Aid.NONE))


@pytest.mark.parametrize("final", [b"good", b"regression", None])
def test_score_only_delivered_final(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, final: bytes | None) -> None:
    stage = tmp_path / Task.CHILD
    stage.mkdir()
    for name in ("prompt.md", "input.json", "main.xsh"):
        (stage / name).touch()
    graded = []

    async def guest(kit, host, stage, calls, author):
        calls.extend([link.Call(0, None, output=25, reasoning=10), link.Call(1, b"bad"),
                      link.Call(2, b"good"), link.Call(3, b"good")])
        if final is None:
            raise link.GuestDeadline
        (stage / "console.log").write_bytes(b"GUEST-READY\nFX-STATUS 0\nARTIFACT "
                                           + base64.b64encode(final) + b"\nVM-LINKED\n")
        return 0

    def judge(driver, target, expected, source):
        graded.append(source)
        return source == b"good"

    monkeypatch.setattr(link, "guest", guest)
    monkeypatch.setattr(runner, "judge", judge)
    result = asyncio.run(runner.ticket(tmp_path, tmp_path, tmp_path, stage, [], "", link.completion))
    assert result.accepted == (final == b"good")
    assert result.first_observed_pass is False and result.first_correct_s == 2
    assert graded == ([b"bad", b"good", final] if final == b"regression" else [b"bad", b"good"])
    assert (stage / "proposal.patch").exists() == result.accepted
    assert (result.outcome is runner.Outcome.TIMEOUT) == (final is None)
    saved = json.loads((stage / "result.json").read_text())
    assert "snapshot" not in saved["calls"][1]
    report = runner.summary([result], 180)
    assert report["verified_per_hour"] == (20 if result.accepted else 0)
    assert report["missing_output"] == report["missing_reasoning"] == 3
    assert report["output"] == 25 and report["reasoning"] == 10


def test_queue_usage(capsys: pytest.CaptureFixture) -> None:
    for flags in ([], ["-h"], ["--help"]):
        with pytest.raises(SystemExit) as stop:
            runner.parse(flags)
        assert stop.value.code == 0
        help_text = capsys.readouterr().out
        assert "Maintained by Joshua Li" in help_text and "CODEMODE_ROOT" in help_text
        sample = next(line for line in help_text.splitlines() if "python3 lab/autonomy.py" in line)
        assert runner.parse(sample.split()[2:]).tasks == [Task.CHILD, Task.TREE]
    for flags in (["--fixture", "--tasks", "returncode"], ["--tasks", "other"],
                  ["--tasks", "overlay", "overlay"], ["--fixture", "--aid", "path"],
                  ["--fixture", "--tools", "discover"], ["--tasks", "publish", "--tools", "unknown"],
                  ["--tasks", "overlay", "--aid", "path", "--aid", "none"], ["--fixture", "--fixture"]):
        with pytest.raises(SystemExit) as stop:
            runner.parse(["unused", *flags])
        assert stop.value.code == 2
    with pytest.raises(SystemExit) as stop:
        runner.parse(["--version"])
    assert stop.value.code == 0 and "(source " in capsys.readouterr().out
    baseline = runner.parse(["out", "--tasks", "publish"])
    discovery = runner.parse(["out", "--tasks", "publish", "--tools=discover"])
    assert "xsht api" not in runner.focus(baseline.tools)
    assert "xsht api" in runner.focus(discovery.tools)
    exports = runner.parse(["out", "--tasks", "native_target", "checksum_assets", "--aid", "module"])
    assert exports.tasks == [Task.TARGET, Task.ASSETS]
    assert runner.hints(Path.cwd(), baseline.aid) == ""
    hint = runner.hints(Path.cwd(), exports.aid)
    assert "`export proc`" in hint and hint.endswith(runner.DOC_RULE)


@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM])
def test_real_interrupt_reaps_preparation(tmp_path: Path, sig: int) -> None:
    out = tmp_path / "records"
    script = tmp_path / "bench/codemode/guest/prepare.xsh"
    script.parent.mkdir(parents=True)
    script.write_text("import os, signal\nprint(os.getpid(), flush=True)\nsignal.pause()\n")
    start = ("import autonomy, sys; from pathlib import Path; "
             "autonomy.checkout = lambda: (Path.cwd(), Path(sys.executable)); autonomy.main()")
    env = os.environ | dict(BUILDLIB_VM=".", GUEST_KERNEL=".", FX_GUEST_BIN=".",
                            PYTHONPATH=str(Path(runner.__file__).parent))
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/agent-context.md").touch()
    with subprocess.Popen([sys.executable, "-c", start, out, "--fixture"], cwd=tmp_path, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        assert proc.stderr is not None
        pid = int(proc.stderr.readline())
        proc.send_signal(sig)
        stdout, stderr = proc.communicate(timeout=10)
        assert proc.returncode == -sig and b"interrupted" in stderr and not stdout, stderr
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)
    assert list(out.iterdir()) == [out / "plan.json"]
    assert json.loads((out / "plan.json").read_text())["tasks"] == []
