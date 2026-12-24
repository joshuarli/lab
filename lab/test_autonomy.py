import asyncio
import base64
from contextlib import asynccontextmanager
from dataclasses import asdict, replace
import errno
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import threading

import pytest

import autonomy as runner
import guest_inference as link
from xsh_cli import Task
from xsh_port import BINDING, CONTROL, GUIDANCE, PAIRED, Track


@pytest.fixture
def request_body(monkeypatch: pytest.MonkeyPatch) -> dict:
    tools = [dict(function=dict(name=name)) for name in sorted(link.TOOLS)]
    encoded = json.dumps(tools, sort_keys=True, separators=(",", ":")).encode()
    monkeypatch.setattr(link, "SCHEMA", hashlib.sha256(encoded).hexdigest())
    return dict(model=link.OQ4E.name, stream=True, messages=[dict(role="user", content="hello")], tools=tools)


def test_text_only_local_request(request_body: dict) -> None:
    body = request_body | dict(max_tokens=99999, temperature=0, base_url="ignored", credentials="ignored")
    body["tools"].append(dict(function=dict(name="delegate")))
    body["messages"][0]["url"] = "ignored"
    data, shells, compaction = link.request(json.dumps(body).encode(), link.OQ4E)
    fixed = json.loads(data)
    assert not shells and not compaction
    assert fixed["messages"] == [dict(role="user", content="hello")]
    assert fixed["max_tokens"] == 2048 and fixed["temperature"] == 1 and fixed["stream_options"]["include_usage"]
    assert [t["function"]["name"] for t in fixed["tools"]] == sorted(link.TOOLS)
    assert link.request(json.dumps(body).encode(), link.OQ4E, prompt="hello") == (data, shells, False)
    with pytest.raises(ValueError, match="initial FX prompt"):
        link.request(json.dumps(body).encode(), link.OQ4E, prompt="other")
    assert "base_url" not in fixed and "credentials" not in fixed
    for changed in (dict(model="other"), dict(stream=1), dict(messages=[]), dict(messages=[None]),
                    dict(tools=[]), dict(tools=[{}]), dict(messages=[dict(role="user", content=[])]),
                    dict(messages=[dict(role="assistant", tool_calls=[{}])])):
        with pytest.raises(ValueError):
            link.request(json.dumps(body | changed).encode(), link.OQ4E)


def test_host_selects_thinking_without_changing_fx(request_body: dict) -> None:
    request_body.update(model=link.INT4.name, reasoning_effort="high",
                        chat_template_kwargs={"enable_thinking": True})
    raw = json.dumps(request_body).encode()
    standard, _, _ = link.request(raw, link.INT4)
    disabled, _, _ = link.request(raw, link.INT4_NO_THINKING)
    expected = json.loads(standard)
    assert expected["chat_template_kwargs"] == link.SAMPLING["chat_template_kwargs"]
    assert "reasoning_effort" not in expected
    expected["chat_template_kwargs"] = dict(enable_thinking=False)
    assert json.loads(disabled) == expected
    assert link.settings(link.INT4_NO_THINKING) == link.settings(link.INT4)
    assert link.INT4_NO_THINKING.pins == link.INT4.pins


def test_adaptive_budget_changes_only_limits(request_body: dict) -> None:
    request_body.update(model=link.INT4.name, max_tokens=99999)
    raw = json.dumps(request_body).encode()
    standard, adaptive = (json.loads(link.request(raw, model)[0]) for model in (link.INT4, link.INT4_ADAPTIVE))
    assert adaptive == standard | dict(max_tokens=4096) and standard["max_tokens"] == 2048
    before, after = link.settings(link.INT4), link.settings(link.INT4_ADAPTIVE)
    metadata = after["providers"]["omlx"]["model_metadata"][link.INT4.name]
    assert (before["max_agent_steps"], after["max_agent_steps"], metadata["max_output_tokens"]) == (12, 24, 4096)
    metadata["max_output_tokens"] = 2048
    assert after | dict(max_agent_steps=12) == before


def test_extra_calls_require_recent_edits() -> None:
    def used(*sources: bytes | None) -> list[link.Call]:
        return [link.Call(0, source) for source in sources]

    fixed, adaptive = link.INT4.budget, link.INT4_ADAPTIVE.budget
    changing = [str(n).encode() for n in range(24)]
    idle = [b"same"] * 12
    assert fixed.admits(used(*changing[:11]), b"new") and not fixed.admits(used(*changing[:12]), b"new")
    assert adaptive.admits(used(*idle[:11]), b"same")
    assert not adaptive.admits(used(*idle), b"same")
    assert not adaptive.admits(used(*[None] * 12), None)
    assert adaptive.admits(used(*idle), b"new")
    assert adaptive.admits(used(*idle[:9], b"old", b"same", b"same"), b"same")
    assert not adaptive.admits(used(*idle[:8], b"old", b"same", b"same", b"same"), b"same")
    assert adaptive.admits(used(*changing[:23]), b"new")
    assert not adaptive.admits(used(*changing), b"new")


def test_only_pinned_followup_compaction_can_omit_tools() -> None:
    system = dict(role="system", content=link.COMPACTION_SYSTEM)
    user = dict(role="user", content="[Turn in progress]\nWork so far")
    messages = [system, user]
    body = dict(messages=messages, stream=True, model=link.INT4.name, max_tokens=9000,
                base_url="ignored", tool_choice="required", temperature=0)
    data, shells, compaction = link.request(json.dumps(body).encode(), link.INT4)
    assert compaction and not shells
    assert json.loads(data) == dict(messages=messages, model=link.INT4.name, stream=True,
                                    stream_options=dict(include_usage=True), max_tokens=2048, **link.SAMPLING)
    with pytest.raises(ValueError, match="compaction"):
        link.request(json.dumps(body).encode(), link.INT4, prompt=user["content"])
    for change in [dict(model=link.OQ4E.name), dict(stream=False), dict(tools=[]), dict(tools=None),
                   dict(messages=[user]), dict(messages=[system, user, user]),
                   dict(messages=[system | {"content": "other"}, user]),
                   dict(messages=[system, user | {"role": "tool"}]),
                   dict(messages=[system, user | {"tool_call_id": "a"}]),
                   dict(messages=[system, user | {"content": ""}])]:
        with pytest.raises(ValueError):
            link.request(json.dumps(body | change).encode(), link.INT4)


@pytest.mark.parametrize("selected,other", [(link.INT4, link.OQ4E), (link.OQ4E, link.INT4)])
def test_guest_cannot_switch_model(request_body: dict, selected: link.Model, other: link.Model) -> None:
    settings = link.settings(selected)
    assert settings["models"] == {"omlx": selected.name}
    assert settings["providers"]["omlx"]["base_url"] == "http://127.0.0.1:8000/v1"
    metadata = settings["providers"]["omlx"]["model_metadata"]
    assert list(metadata) == [selected.name] and metadata[selected.name]["context_window"] == selected.context
    body = json.dumps(request_body | dict(model=selected.name)).encode()
    fixed, _, _ = link.request(body, selected)
    assert json.loads(fixed)["model"] == selected.name
    with pytest.raises(ValueError, match="unexpected inference route"):
        link.request(body, other)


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
    _, observed, _ = link.request(json.dumps(request_body).encode(), link.OQ4E)
    assert observed == (link.Shell(link.Command.API, 0), link.Shell(link.Command.CHECK, 2),
                        link.Shell(link.Command.API, None), link.Shell(link.Command.OTHER, None),
                        link.Shell(link.Command.CHECK, 0), link.Shell(link.Command.SOLUTION, 2))
    messages.append(dict(role="user", content="next"))
    assert link.shell_results(messages) == ()


@pytest.mark.parametrize(("command", "output", "expected"), [
    (link.LINT_COMMAND, "note[lint.try-result-match]: discarded\nprivate", True),
    (link.LINT_COMMAND, "example note[lint.try-result-match]: private", False),
    (link.LINT_COMMAND, "note[lint.other]: private", False),
    (link.LINT_COMMAND, None, None),
    ("xsht lint solution.xsh", "note[lint.try-result-match]: discarded", None),
])
def test_lint_receipt(command: str, output: str | None, expected: bool | None) -> None:
    call = dict(id="a", function=dict(name="shell", arguments=json.dumps(dict(command=command))))
    result = dict(role="tool", tool_call_id="a", content=json.dumps(dict(exit_code=0, output_delta=output)))
    [observation] = link.shell_results([dict(role="assistant", tool_calls=[call]), result])
    kind = link.Command.LINT if command == link.LINT_COMMAND else link.Command.OTHER
    assert asdict(observation) == dict(command=kind, status=0, nested_result_note=expected)


def test_lint_requires_guidance_before_boot(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("CODEMODE_MODULE_REVISION", CONTROL.module_revision)
    monkeypatch.delenv("CODEMODE_HARNESS_REVISION", raising=False)
    out = tmp_path / "rejected"
    with pytest.raises(ValueError, match="guidance track"):
        asyncio.run(runner.queue(out, [Task.SAVE], runner.Aid.NONE, runner.ToolUse.LINT))
    assert not out.exists()


def test_prompt_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    child = link.child

    async def stream(prompt: object, model: link.Model = link.OQ4E, delta: dict | None = None) -> link.Call:
        usage = dict(completion_tokens=12, completion_tokens_details=dict(reasoning_tokens=5), prompt_tokens=prompt)
        data = "data: " + json.dumps(dict(model=link.OQ4E.name, choices=[dict(delta=delta)], usage=usage)) + "\n\ndata: [DONE]\n"
        def reply(*args, **kw):
            assert args[-1] == "http://127.0.0.1:18124/v1/chat/completions"
            return child(sys.executable, "-c", "import sys; sys.stdin.read(); print(sys.argv[1])", data, **kw)

        monkeypatch.setattr(link, "child", reply)
        call = link.Call(0)
        events = [event async for event in link.completion(b"{}", call, model)]
        assert len(events) == 1 and call.output == 12 and call.reasoning == 5
        return call

    assert asyncio.run(stream(4312)).prompt_tokens == 4312
    assert asyncio.run(stream(None)).prompt_tokens is None
    assert asyncio.run(stream(42, delta={"role": "assistant", "content": ""})).first_output_s is None
    for delta in ({"content": "ok"}, {"reasoning_content": "a"}, {"tool_calls": [{"function": {"name": "shell"}}]}):
        delay = asyncio.run(stream(42, delta=delta)).first_output_s
        assert delay is not None and delay > 0
    with pytest.raises(ValueError, match="unexpected oMLX completion"):
        asyncio.run(stream(4312, link.INT4))
    for invalid in (-1, True, "100"):
        with pytest.raises(ValueError, match="usage"):
            asyncio.run(stream(invalid))


def test_refused_request_is_distinct_from_a_broken_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    class Refuse(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            self.send_error(400)

        def log_message(self, *args: object) -> None:
            pass

    async def ask() -> None:
        async for _ in link.completion(b"{}", link.Call(0), link.NEUTRINO):
            pass

    with HTTPServer(("127.0.0.1", 0), Refuse) as server:
        monkeypatch.setattr(link, "HOST_PORT", server.server_port)
        threading.Thread(target=server.handle_request).start()
        with pytest.raises(link.RequestRefused):
            asyncio.run(ask())


def test_role_profile_offers_only_its_pinned_tools() -> None:
    tools = [dict(function=dict(name=name)) for name in ("glob_files", "grep_files", "read_file", "shell")]
    encoded = json.dumps(tools[:3], sort_keys=True, separators=(",", ":")).encode()
    scout = link.Toolset(frozenset({"glob_files", "grep_files", "read_file"}), hashlib.sha256(encoded).hexdigest())
    model = replace(link.NEUTRINO, tools=scout)
    unknown = dict(id="a", type="function", function=dict(name="bash", arguments="{}"))
    messages = [dict(role="user", content="hello"), dict(role="assistant", content=None, tool_calls=[unknown])]
    body = dict(model=model.name, stream=True, messages=messages, tools=tools)
    data, _, _ = link.request(json.dumps(body).encode(), model)
    assert json.loads(data)["tools"] == tools[:3]
    assert json.loads(data)["messages"][1]["tool_calls"] == [unknown]
    with pytest.raises(ValueError, match="tool definitions changed"):
        link.request(json.dumps(body | dict(tools=tools[:2])).encode(), model)


def unused_stream(body, call):
    raise AssertionError("unexpected inference")


def test_serial_limits(request_body: dict) -> None:
    async def trial(frame: bytes, *, full: bool = False, valid: bool = False) -> None:
        reader = asyncio.StreamReader()
        reader.feed_data(frame)
        reader.feed_eof()
        initial = link.INT4.budget.calls if full else 0
        calls = [link.Call(0) for _ in range(initial)]

        class Writer:
            closed = False

            def close(self):
                self.closed = True

            async def wait_closed(self):
                pass

        writer = Writer()
        with pytest.raises(link.GuestCallLimit if valid else (ValueError, asyncio.IncompleteReadError)):
            await link.exchange(reader, writer, 0, calls, link.Author(link.OQ4E, unused_stream),
                                prompt="hello", paired=False)
        assert len(calls) == initial and writer.closed

    for frame in (b"0 -\n", b"1048577 -\n", b"20 !\n{}", b"2 *\n{}", b"2 \n{}", b"2 -\n{}"):
        asyncio.run(trial(frame))
        asyncio.run(trial(frame, full=True))
    body = json.dumps(request_body).encode()
    asyncio.run(trial(f"{len(body)} -\n".encode() + body, full=True, valid=True))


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


@pytest.mark.parametrize("model", [link.OQ4E, link.OQ4E_DFLASH, link.INT4])
def test_pin_all_model_files(tmp_path: Path, model: link.Model) -> None:
    for name, revision in model.pins.items():
        root = tmp_path / name
        download = root / ".cache/huggingface/download"
        download.mkdir(parents=True)
        for file in ("config.json", "model.safetensors"):
            (root / file).write_bytes(b"test")
            (download / f"{file}.metadata").write_text(revision + "\n")
    runner.verify_models(tmp_path, model)
    config = runner.model_settings(tmp_path, model)
    assert config["dflash_enabled"] is (model is not link.OQ4E)
    assert config["max_context_window"] == model.context
    assert config.get("external_engine") == model.external_engine
    if model.draft:
        assert config["dflash_draft_model"] == str(tmp_path / model.draft.name)
        assert len(model.pins) == 2
    else:
        assert "dflash_draft_model" not in config and len(model.pins) == 1
        with pytest.raises(FileNotFoundError):
            runner.verify_models(tmp_path, link.OQ4E_DFLASH)
    checkpoint = model.draft or model
    metadata = tmp_path / checkpoint.name / ".cache/huggingface/download/model.safetensors.metadata"
    metadata.write_text("other\n")
    with pytest.raises(ValueError):
        runner.verify_models(tmp_path, model)
    metadata.unlink()
    with pytest.raises(ValueError):
        runner.verify_models(tmp_path, model)


def test_unverified_splash_is_never_unpacked(tmp_path: Path) -> None:
    archive = tmp_path / "other.tgz"
    with pytest.raises(ValueError, match="local Splash"):
        asyncio.run(runner.prepare_splash(tmp_path, archive))
    archive.write_bytes(b"wrong build")
    with pytest.raises(ValueError, match="pinned arm64"):
        asyncio.run(runner.prepare_splash(tmp_path, archive))
    assert list(tmp_path.iterdir()) == [archive]


@pytest.mark.parametrize("width", [1, 2, 4])
def test_int4_sets_both_request_limits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, width: int) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(link, "HOST_PORT", 0)
    monkeypatch.setattr(runner.omlx_build, "verify", lambda *args: None)
    monkeypatch.setattr(runner, "verify_models", lambda *args: None)
    monkeypatch.setattr(runner, "memory_sample", lambda: (1, 12))
    monkeypatch.setattr(runner, "attest", lambda *args: None)
    monkeypatch.setattr(runner, "loaded", lambda model: model == link.INT4)
    archive = tmp_path / "archive"
    archive.write_bytes(b"fixture")
    monkeypatch.setattr(runner, "SPLASH_SHA256", hashlib.sha256(archive.read_bytes()).hexdigest())
    commands = []

    class Process:
        returncode = None

        async def wait(self):
            return 0

    @asynccontextmanager
    async def fake(*command, cwd, **kwargs):
        commands.append(command[1])
        if command[1] == "serve":
            assert command[command.index("--max-concurrent-requests") + 1] == str(width)
            settings = json.loads((cwd / "settings.json").read_bytes())["integrations"]
            assert settings["splash_max_concurrent_requests"] == width
            assert settings["splash_max_memory_gb"] == 28
            assert list((cwd / "models").iterdir()) == [cwd / "models" / link.INT4.name]
        yield Process()

    monkeypatch.setattr(link, "child", fake)

    async def attempt() -> None:
        async with runner.serving(tmp_path, link.INT4, archive, width) as author:
            assert author.model == link.INT4

    asyncio.run(attempt())
    assert commands == ["-xzf", "serve"]


def test_dedicated_server_refuses_conflicts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))

    async def attempt():
        async with runner.serving(tmp_path, link.OQ4E, None):
            pytest.fail("reused a server")

    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        busy.setblocking(False)
        monkeypatch.setattr(link, "HOST_PORT", busy.getsockname()[1])
        with pytest.raises(OSError) as failure:
            asyncio.run(attempt())
        assert failure.value.errno == errno.EADDRINUSE
        with pytest.raises(BlockingIOError):
            busy.accept()

    (tmp_path / ".omlx").mkdir()
    (tmp_path / ".omlx/serve.pid").write_text(str(os.getpid()))
    with pytest.raises(RuntimeError, match="daily oMLX"):
        asyncio.run(attempt())
    assert not (tmp_path / "serve.log").exists()


@pytest.mark.parametrize(("pressure", "stats", "expected"), [
    ("1\n", "Swapins: 24.\nSwapouts:         17.\n", (1, 17)),
    ("2", "Swapouts: 0\n", (2, 0)),
    ("", "Swapouts: 9.\n", None),
    ("1", "Swapins: 200.\n", None),
    ("1", "Swapouts: 9x.\n", None),
    ("1", "Swapouts: 1.\nSwapouts: 2.\n", None),
])
def test_memory_sample(monkeypatch: pytest.MonkeyPatch, pressure: str, stats: str,
                       expected: tuple[int, int] | None) -> None:
    def probe(command, *, timeout, text):
        assert timeout == 10 and text
        return {("/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"): pressure,
                ("/usr/bin/vm_stat",): stats}[tuple(command)]

    monkeypatch.setattr(subprocess, "check_output", probe)
    if expected is None:
        with pytest.raises(RuntimeError, match="cannot determine"):
            runner.memory_sample()
    else:
        assert runner.memory_sample() == expected


def test_refuse_pressure_before_server_start(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(link, "HOST_PORT", 0)
    monkeypatch.setattr(runner.omlx_build, "verify", lambda *args: None)
    monkeypatch.setattr(runner, "verify_models", lambda *args: None)
    monkeypatch.setattr(runner, "memory_sample", lambda: (2, 41))
    monkeypatch.setattr(link, "child", lambda *args, **kwargs: pytest.fail("spawned server"))

    async def attempt() -> None:
        async with runner.serving(tmp_path, link.OQ4E, None):
            pytest.fail("started server")

    with pytest.raises(RuntimeError, match="pressure level 2"):
        asyncio.run(attempt())
    assert json.loads((tmp_path / "pressure.jsonl").read_bytes())["swapouts"] == 41
    assert not (tmp_path / "complete.json").exists()


@pytest.mark.parametrize("waiting_on", ["attest", "loaded"])
def test_pressure_cancels_server_while_probing_startup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                     waiting_on: str) -> None:
    probing = threading.Event()
    stopped = threading.Event()
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(link, "HOST_PORT", 0)
    monkeypatch.setattr(runner.omlx_build, "verify", lambda *args: None)
    monkeypatch.setattr(runner, "verify_models", lambda *args: None)
    monkeypatch.setattr(runner, "SAMPLE_SECONDS", 0.01)
    monkeypatch.setattr(runner, "memory_sample", lambda: (2 if probing.is_set() else 1, 42))

    class Process:
        returncode = None

    @asynccontextmanager
    async def server(*command, **kwargs):
        try:
            yield Process()
        finally:
            stopped.set()

    def stalled(_):
        probing.set()
        if not stopped.wait(2):
            raise AssertionError("startup stalled the pressure monitor")
        return True

    monkeypatch.setattr(link, "child", server)
    monkeypatch.setattr(runner, "attest", lambda process: None)
    monkeypatch.setattr(runner, waiting_on, stalled)

    async def attempt() -> None:
        async with runner.serving(tmp_path, link.OQ4E, None):
            pytest.fail("became ready under pressure")

    with pytest.raises(RuntimeError, match="pressure level 2"):
        asyncio.run(attempt())
    assert stopped.is_set()


@pytest.mark.parametrize(("samples", "reason"), [
    ([(1, 9), (2, 9)], "pressure level 2"),
    ([(1, n) for n in (0, 1, 2, 3, 3, 4, 5, 6, 7)], "four consecutive"),
    ([(1, 7), (1, 6)], "backwards"),
])
def test_pressure_stops_active_work(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                    samples: list[tuple[int, int]], reason: str) -> None:
    stream = iter(samples)
    monkeypatch.setattr(runner, "SAMPLE_SECONDS", 0)
    monkeypatch.setattr(runner, "memory_sample", lambda: next(stream))
    events = []

    async def work() -> None:
        async with asyncio.timeout(5), runner.memory_guard(tmp_path):
            events.append("started")
            try:
                await asyncio.Event().wait()
            finally:
                events.append("stopped")

    with pytest.raises(RuntimeError, match=reason):
        asyncio.run(work())
    assert events == ["started", "stopped"]
    rows = [json.loads(line) for line in (tmp_path / "pressure.jsonl").read_text().splitlines()]
    assert [(row["pressure"], row["swapouts"]) for row in rows] == samples


def test_cancel_during_child_shutdown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "memory_sample", lambda: (1, 9))
    stopping = link.stop_child

    async def exercise() -> None:
        closing = asyncio.Event()

        async def notify(process, shutdown):
            closing.set()
            await stopping(process, shutdown)

        monkeypatch.setattr(link, "stop_child", notify)

        async def run() -> None:
            code = ("import os, signal; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
                    "print(os.getpid(), flush=True); signal.pause()")
            async with (runner.memory_guard(tmp_path),
                        link.child(sys.executable, "-c", code, shutdown=0.2, stdout=asyncio.subprocess.PIPE) as child):
                assert child.stdout
                pid = int(await child.stdout.readline())
                assert pid == child.pid
                process.append(child)

        process: list[asyncio.subprocess.Process] = []
        task = asyncio.create_task(run())
        async with asyncio.timeout(5):
            await closing.wait()
            task.cancel(signal.SIGINT)
            with pytest.raises(asyncio.CancelledError) as caught:
                await task
        assert caught.value.args == (signal.SIGINT,)
        assert process[0].returncode == -signal.SIGKILL

    asyncio.run(exercise())


@pytest.mark.parametrize("width", [1, 2, 4])
def test_pressure_cancels_disposable_guest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, width: int) -> None:
    if "FX_GUEST_BIN" not in os.environ:
        pytest.skip("requires Buildlib and the pinned arm64 tools")
    root = tmp_path / "trial"
    active = threading.Event()
    barrier = asyncio.Barrier(width)
    tasks = [Task.CHILD, Task.TREE, Task.HOST, Task.MEMORY, Task.SAVE]
    monkeypatch.setattr(runner, "SAMPLE_SECONDS", 0.05)
    monkeypatch.setattr(runner, "memory_sample", lambda: (2 if active.is_set() else 1, 41))

    async def stream(body, call):
        yield next(runner.scripted_reply(1, None, link.INT4))
        await barrier.wait()
        active.set()
        await asyncio.Event().wait()

    @asynccontextmanager
    async def scripted(directory: Path, model: link.Model, archive: Path | None, lanes: int):
        assert lanes == width and model == link.INT4
        async with runner.memory_guard(directory):
            yield link.Author(model, stream)

    monkeypatch.setattr(runner, "serving", scripted)

    async def work() -> None:
        async with asyncio.timeout(60):
            await runner.queue(root, tasks, runner.Aid.NONE, int4=tmp_path / "archive", lanes=width)

    with pytest.raises(RuntimeError, match="pressure level 2"):
        asyncio.run(work())
    assert active.is_set()
    for task in tasks[:width]:
        stage = root / task
        assert "terminating on signal 15" in (stage / "qemu.log").read_text()
        assert not (stage / "guest.cpio").exists() and not (stage / "result.json").exists()
    assert not (root / tasks[width] / "payload").exists()
    assert not (root / "complete.json").exists()


def test_live_model_requires_expected_engine_and_context(monkeypatch: pytest.MonkeyPatch) -> None:
    class Status:
        status = 200

        def request(self, method, path):
            assert method == "GET" and path == "/v1/models/status"

        def getresponse(self):
            return self

        def read(self, length):
            return json.dumps(dict(models=[row])).encode()

        def close(self):
            pass

    def connection(host, port, **kw):
        assert (host, port) == ("127.0.0.1", 18124)
        return Status()

    monkeypatch.setattr(runner.http.client, "HTTPConnection", connection)
    for model in (link.INT4, link.OQ4E):
        row = dict(id=model.name, loaded=True, is_loading=True, max_context_window=model.context,
                   external_engine=model.external_engine)
        assert not runner.loaded(model)
        row["is_loading"] = False
        assert runner.loaded(model)
        row["max_context_window"] = 8192
        with pytest.raises(RuntimeError, match="context"):
            runner.loaded(model)
        row.update(max_context_window=model.context, external_engine=None if model.external_engine else "splash")
        with pytest.raises(RuntimeError, match="engine"):
            runner.loaded(model)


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
    author = link.Author(link.OQ4E, unused_stream)
    result = asyncio.run(runner.ticket(tmp_path, tmp_path, tmp_path, stage, [], "", author, lane=1, origin=0))
    assert result.accepted == (final == b"good")
    assert result.first_observed_pass is False and result.first_correct_s == 2
    assert graded == ([b"bad", b"good", final] if final == b"regression" else [b"bad", b"good"])
    assert (stage / "proposal.patch").exists() == result.accepted
    assert (result.outcome is runner.Outcome.TIMEOUT) == (final is None)
    saved = json.loads((stage / "result.json").read_text())
    assert "snapshot" not in saved["calls"][1]
    if result.accepted:
        assert saved["proposal_sha256"] == hashlib.sha256((stage / "proposal.patch").read_bytes()).hexdigest()
    else:
        assert saved["proposal_sha256"] is None
    report = runner.summary([result], 180)
    assert report["verified_per_hour"] == (20 if result.accepted else 0)
    assert report["missing_output"] == report["missing_reasoning"] == 3
    assert report["output"] == 25 and report["reasoning"] == 10


def test_module_seed_is_not_an_edit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    stage = tmp_path / Task.SETTLE
    stage.mkdir()
    parent = b"# unchanged\n"
    (stage / "parent.xsh").write_bytes(parent)
    (stage / "prompt.md").write_bytes(parent + b"trailing text")
    with pytest.raises(ValueError, match="complete parent"):
        author = link.Author(link.OQ4E, unused_stream)
        asyncio.run(runner.ticket(tmp_path, tmp_path, tmp_path, stage, [], "", author, lane=1, origin=0))
    assert not (stage / "payload").exists()
    calls = [link.Call(0, None), link.Call(1, parent)]
    assert not asyncio.run(runner.revisions(tmp_path, stage, [], calls, None, 2, parent))
    monkeypatch.setattr(runner, "judge", lambda *args: False)
    unchanged = asyncio.run(runner.revisions(tmp_path, stage, [], calls, parent, 2, parent))
    assert unchanged == [runner.Edit(2, hashlib.sha256(parent).hexdigest(), False, True)]


@pytest.mark.parametrize("task", list(runner.MODULES))
def test_scripted_module_edit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, task: Task) -> None:
    if "FX_GUEST_BIN" not in os.environ:
        pytest.skip("requires Buildlib and the pinned arm64 tools")
    from xsh_history import CAUSES_FILE, FLEET_BASE, JSON_FILE, SETTLE_FILE, SETTLE_FIX, buildlib_file

    if task is Task.SETTLE:
        parent = buildlib_file(SETTLE_FIX + "^", SETTLE_FILE)
        fixed = buildlib_file(SETTLE_FIX, SETTLE_FILE)
        prefix = parent[:parent.index("## Run typed callbacks")]
        copy = f"tail -c {len(parent.encode())} task.md > solution.xsh"
    elif task is Task.CAUSES:
        parent = buildlib_file(FLEET_BASE, CAUSES_FILE)
        fixed = parent + "\ntest test_settle_preserves_typed_causes { assert true }\n"
        prefix = parent[:parent.index("test test_shared_resources")]
        copy = "tail -c 21427 task.md | head -c 9889 > check_graph.xsh && tail -c 11538 task.md > solution.xsh"
    elif task is Task.JSON:
        parent = buildlib_file(FLEET_BASE, JSON_FILE)
        fixed = parent.replace("json.encode(number)?", 'json.encode(number)?.replace("0.00001", with: "1e-05")')
        prefix = parent[:parent.index("    number is Float =>")]
        copy = "tail -c 5597 task.md | head -c 2593 > image_bytes.xsh && tail -c 3004 task.md > solution.xsh"
    elif task is Task.QUOTED:
        parent = buildlib_file(FLEET_BASE, "targets.xsh")
        fixed = parent.replace("escaped.replace(quote", r'escaped.replace("\u{7}", with: "\\x07").replace(quote')
        prefix = parent[:parent.index("  quote + escaped")]
        copy = "tail -c 3573 task.md > solution.xsh"
    elif task is Task.NUMBERS:
        parent = buildlib_file(FLEET_BASE, "lock_text.xsh")
        fixed = parent.replace('    "expected a digit" => {',
                               '    "expected a digit" if text == "0." => {message: "Extra data", offset: 1}\n'
                               '    "expected a digit" => {')
        prefix = parent[:parent.index('    "expected a digit" => {')]
        copy = "tail -c 9365 task.md | head -c 3573 > targets.xsh && tail -c 5792 task.md > solution.xsh"
    else:
        pytest.fail(f"missing scripted edit for {task}")
    assert fixed.startswith(prefix)
    root = tmp_path / "scripted"
    stage = root / task
    calls = [
        ("shell", dict(action="run", command=copy)),
        ("read_file", dict(path="solution.xsh")),
        ("edit_file", dict(path="solution.xsh", old_string=parent[len(prefix):], new_string=fixed[len(prefix):])),
        ("shell", dict(action="run", command="xsht check solution.xsh")),
    ]
    snapshots = []

    async def scripted(body: bytes, call: link.Call):
        index = len(snapshots)
        snapshots.append(call.snapshot)
        if index == 0:
            assert copy in json.loads(body)["messages"][-1]["content"]
        if index == len(calls):
            assert call.shells == (link.Shell(link.Command.SOLUTION, 0),)
        for event in runner.scripted_reply(index, None if index == len(calls) else calls[index], link.INT4):
            yield event

    @asynccontextmanager
    async def fixture(directory: Path, model: link.Model, archive: Path, lanes: int):
        assert lanes == 1
        assert directory == root and archive == tmp_path / "pinned.tgz"
        assert model == link.INT4
        yield link.Author(model, scripted)

    monkeypatch.setattr(runner, "serving", fixture)
    asyncio.run(runner.queue(root, [task], runner.Aid.NONE, int4=tmp_path / "pinned.tgz"))
    plan = json.loads((root / "plan.json").read_text())
    assert plan["models"] == link.INT4.pins and plan["splash_sha256"] == runner.SPLASH_SHA256
    assert plan["dflash"] is True and plan["context"] == link.INT4.context
    assert snapshots == [None, parent.encode(), parent.encode(), fixed.encode(), fixed.encode()]
    result = json.loads((stage / "result.json").read_text())
    assert len(result["edits"]) == 1 and len(result["calls"]) == 5
    assert result["edits"][0]["sha256"] == hashlib.sha256(fixed.encode()).hexdigest()
    assert (stage / "solution.xsh").read_text() == fixed
    assert not (stage / "guest.cpio").exists() and not (root / "serve.log").exists()
    if task in (Task.QUOTED, Task.NUMBERS):
        assert not result["accepted"] and not result["first_observed_pass"]
        output = json.loads((stage / "execution.json").read_text())
        assert output["exit"] == 0 and not output["stderr"]
        rows = list(map(json.loads, output["stdout"].split("\n")[:-1]))
        if task is Task.QUOTED:
            assert len(rows) == 267 and rows[7][0] == "'\\x07'"
        else:
            assert len(rows) == 69 and rows[-1][0] == "invalid JSON: Extra data: line 1 column 2 (char 1)"
        assert not (stage / "proposal.patch").exists()
        return
    if task is Task.JSON:
        assert not result["accepted"] and not result["first_observed_pass"] and result["cases"] == 75
        output = json.loads((stage / "execution.json").read_text())
        assert output["exit"] == 0 and not output["stderr"]
        rows = list(map(json.loads, output["stdout"].splitlines()))
        assert rows[16:19] == ["1e-05", "-1e-05", "0.000025"]
        assert not (stage / "proposal.patch").exists()
        return
    if task is Task.CAUSES:
        assert not result["accepted"] and not result["first_observed_pass"] and result["cases"] == 8
        assert json.loads((stage / "execution.json").read_text())["stdout"] == '"passed"\n' * 8
        assert not (stage / "proposal.patch").exists()
        return
    assert result["accepted"] and result["first_observed_pass"] and result["cases"] == 11
    patch = (stage / "proposal.patch").read_text()
    assert result["proposal_sha256"] == hashlib.sha256(patch.encode()).hexdigest()
    assert f"--- a/src/buildlib/xsh/{SETTLE_FILE}\n+++ b/src/buildlib/xsh/{SETTLE_FILE}\n" in patch
    assert len(patch) < len(fixed)
    assert json.loads(report(root).stdout)["tasks"][0]["patch"] == "settle/proposal.patch"


def test_failed_lane_stops_siblings() -> None:
    started = asyncio.Event()
    stopped = []

    async def visit(lane: int) -> None:
        if lane == 2:
            await started.wait()
            raise RuntimeError("lost inference")
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            stopped.append(lane)

    with pytest.raises(RuntimeError, match="lost inference"):
        asyncio.run(asyncio.wait_for(runner.run_lanes(2, visit), 5))
    assert stopped == [1]


@pytest.mark.parametrize(("exhaust", "model"), [(False, link.INT4), (True, link.INT4), (False, link.INT4_NO_THINKING),
                                                (True, link.INT4_ADAPTIVE), (False, link.INT4_ADAPTIVE)])
def test_scripted_lanes_share_one_server(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                         exhaust: bool, model: link.Model) -> None:
    if "FX_GUEST_BIN" not in os.environ:
        pytest.skip("requires Buildlib and the pinned arm64 tools")
    root = tmp_path / "trial"
    sources = {task: (runner.REPORT.parent / f"{task}_control.xsh").read_text()
               for task in (Task.HOST, Task.MEMORY)}
    sources[Task.TREE] = "print 0\n"
    barrier = asyncio.Barrier(2)
    starts = []
    attempts = 0
    off = model is link.INT4_NO_THINKING
    revisions = 14 if model is link.INT4_ADAPTIVE and not exhaust else 0
    if exhaust:
        settings = link.settings
        monkeypatch.setattr(link, "settings", lambda model: settings(model) | {"max_agent_steps": link.INT4.budget.calls + 1})

    async def stream(body: bytes, call: link.Call):
        nonlocal attempts
        assert json.loads(body)["chat_template_kwargs"]["enable_thinking"] is not off
        action = None
        if call.snapshot is None:
            prompt = json.loads(body)["messages"][-1]["content"]
            [task] = [t for t in sources if (root / t / "prompt.md").read_text().strip() in prompt]
            if task != Task.TREE:
                await barrier.wait()
            action = "write_file", dict(path="solution.xsh", content=sources[task])
        elif exhaust and call.snapshot == sources[Task.HOST].encode():
            attempts += 1
            action = "shell", dict(action="run", command=f"echo {attempts}")
        elif attempts < revisions and call.snapshot == (sources[Task.HOST] + "\n" * attempts).encode():
            attempts += 1
            action = "write_file", dict(path="solution.xsh", content=sources[Task.HOST] + "\n" * attempts)
        for event in runner.scripted_reply(1 + attempts, action, link.INT4):
            yield event

    @asynccontextmanager
    async def serve(directory: Path, chosen: link.Model, archive: Path, lanes: int):
        assert directory == root and chosen == model and lanes == 2
        starts.append(archive)
        yield link.Author(chosen, stream)

    monkeypatch.setattr(runner, "serving", serve)
    archive = tmp_path / "pinned.tgz"
    args = runner.parse([str(root), "--tasks", *sources, "--int4", str(archive), "--lanes", "2",
                         *(["--no-thinking"] if off else ["--adaptive"] if model is link.INT4_ADAPTIVE else [])])
    asyncio.run(asyncio.wait_for(runner.run(args), 60))
    assert starts == [archive]
    result = report(root)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["config"]["lanes"] == 2 and data["summary"]["verified"] == (1 if exhaust else 2)
    assert data["config"]["enable_thinking"] is not off
    assert [row["task"] for row in data["tasks"]] == list(sources)
    for task, source in sources.items():
        if task == Task.HOST and exhaust:
            assert attempts == link.INT4.budget.calls - 1
            row = data["tasks"][0]
            assert row["outcome"] == "call_limit" and row["first_observed_pass"] and not row["accepted"]
            for name in ("guest.cpio", "proposal.patch", "solution.xsh"):
                assert not (root / task / name).exists()
            continue
        assert (root / task / "solution.xsh").read_text() == source + "\n" * (revisions if task == Task.HOST else 0)
        assert (root / task / "proposal.patch").exists() == (task != Task.TREE)
    if revisions:
        assert data["tasks"][0]["calls"] == revisions + 2
    first, second, third = [json.loads((root / task / "result.json").read_text()) for task in sources]
    assert (first["lane"], second["lane"]) == (1, 2)
    assert second["start_s"] < first["start_s"] + first["agent_s"]
    prior = [first, second][third["lane"] - 1]
    assert third["start_s"] >= prior["start_s"] + prior["total_s"]


def test_queue_usage(capsys: pytest.CaptureFixture) -> None:
    for flags in ([], ["-h"], ["--help"]):
        with pytest.raises(SystemExit) as stop:
            runner.parse(flags)
        assert stop.value.code == 0
        help_text = capsys.readouterr().out
        assert "Maintained by Joshua Li" in help_text and "CODEMODE_ROOT" in help_text
        samples = [runner.parse(line.split()[2:]) for line in help_text.splitlines() if "python3 lab/autonomy.py" in line]
        assert samples[0].tasks == [Task.CHILD, Task.TREE]
        assert samples[1].report and samples[1].out == samples[0].out
        assert "https://github.com/joshuarli/lab" in help_text
    for flags in (["--fixture", "--tasks", "returncode"], ["--tasks", "other"],
                  ["--tasks", "overlay", "overlay"], ["--fixture", "--aid", "path"],
                  ["--fixture", "--tools", "discover"], ["--tasks", "publish", "--tools", "unknown"],
                  ["--tasks", "overlay", "--aid", "path", "--aid", "none"], ["--fixture", "--fixture"],
                  ["--report", "--fixture"], ["--report", "--tasks", "overlay"], ["--report", "--report"],
                  ["--report", "--int4", "a"], ["--fixture", "--int4", "a"],
                  ["--report", "--dflash"], ["--fixture", "--dflash"],
                  ["--tasks", "publish", "--no-thinking"], ["--fixture", "--no-thinking"],
                  ["--tasks", "settle", "--int4", "a", "--no-thinking", "--no-thinking"],
                  ["--tasks", "publish", "--adaptive"], ["--fixture", "--adaptive"], ["--report", "--adaptive"],
                  ["--tasks", "settle", "--int4", "a", "--adaptive", "--adaptive"],
                  ["--tasks", "settle", "--int4", "a", "--adaptive", "--no-thinking"],
                  ["--report", "--no-thinking"], ["--tasks", "settle", "--dflash", "--no-thinking"],
                  ["--tasks", "settle", "--dflash", "--dflash"],
                  ["--tasks", "settle", "--dflash", "--int4", "a"],
                  ["--tasks", "settle", "--int4", "a", "--int4", "b"],
                  ["--report", "--lanes", "1"], ["--fixture", "--lanes", "3"],
                  ["--fixture", "--lanes", "2", "--lanes", "2"],
                  ["--tasks", "returncode", "overlay", "--lanes", "2"],
                  ["--tasks", "overlay", "--lanes", "2", "--int4", "a"],
                  ["--report", "--tools", "check"], ["--report", "--aid", "none"]):
        with pytest.raises(SystemExit) as stop:
            runner.parse(["unused", *flags])
        assert stop.value.code == 2
    with pytest.raises(SystemExit) as stop:
        runner.parse(["--version"])
    assert stop.value.code == 0 and "(source " in capsys.readouterr().out
    baseline = runner.parse(["out", "--tasks", "publish"])
    assert baseline.int4 is None and not baseline.dflash and baseline.lanes == 1
    assert runner.parse(["out", "--fixture", "--lanes", "4"]).lanes == 4
    assert runner.parse(["out", "--tasks", "returncode", "overlay", "--int4", "a", "--lanes", "2"]).lanes == 2
    speculative = runner.parse(["out", "--tasks", "settle", "--dflash"])
    assert speculative.int4 is None and speculative.dflash
    official = runner.parse(["out", "--tasks", "settle", "--int4", "splash.tgz"])
    assert official.int4 == Path("splash.tgz") and not official.no_thinking and not official.adaptive
    assert runner.parse(["out", "--tasks", "settle", "--int4", "a", "--adaptive"]).adaptive
    assert runner.parse(["out", "--tasks", "settle", "--int4", "a", "--no-thinking"]).no_thinking
    discovery = runner.parse(["out", "--tasks", "publish", "--tools=discover"])
    lint = runner.parse(["out", "--tasks", "publish", "--tools=lint"])
    assert runner.focus(lint.tools) == runner.focus(baseline.tools).replace(
        "xsht check", "xsht lint --only lint.try-result-match")
    assert "xsht api" not in runner.focus(baseline.tools)
    assert "xsht api" in runner.focus(discovery.tools)
    exports = runner.parse(["out", "--tasks", "native_target", "checksum_assets", "--aid", "module"])
    assert exports.tasks == [Task.TARGET, Task.ASSETS]
    assert runner.hints(Path.cwd(), baseline.aid) == ""
    hint = runner.hints(Path.cwd(), exports.aid)
    assert "`export proc`" in hint and hint.endswith(runner.DOC_RULE)


@pytest.fixture
def records(tmp_path: Path) -> Path:
    if "CODEMODE_XSH" not in os.environ:
        pytest.skip("requires the trusted native XSH reader")
    root = tmp_path / "queue records"
    plan = dict(tasks=[Task.CHILD, Task.TREE, Task.SAVE], aid="both", calls=link.INT4.budget.calls, max_tokens=link.INT4.budget.tokens,
                **asdict(CONTROL), build=runner.BUILD, models=link.OQ4E.pins,
                host={"private": "unreported"})
    for name in plan["tasks"]:
        (root / name).mkdir(parents=True)
    runner.save(root / "plan.json", plan)
    source = b'fail "never execute proposed code"\n'
    stage = root / Task.CHILD
    (stage / "solution.xsh").write_bytes(source)
    patch = runner.proposal(stage, source)
    passed = hashlib.sha256(source).hexdigest()
    failed = hashlib.sha256(b"incomplete").hexdigest()
    results = [
        runner.Result(Task.CHILD, 4, runner.Outcome.SUBMITTED, True,
                      [runner.Edit(1.0, failed, False, False), runner.Edit(2.0, passed, True, True)],
                      False, 2.0, "prompt", 3.0, 4.0, [link.Call(0, output=9, reasoning=3, prompt_tokens=60),
                                                     link.Call(1, output=7, prompt_tokens=90)], patch),
        runner.Result(Task.TREE, 6, runner.Outcome.TIMEOUT, False, [runner.Edit(1.0, passed, True, False)],
                      True, 1.0, "prompt", 5.0, 6.0, [link.Call(0)], None),
        runner.Result(Task.SAVE, 6, runner.Outcome.FAILED, False, [], None, None, "prompt", 1.0, 1.0,
                      [link.Call(0, output=0, reasoning=0)], None),
    ]
    for result in results:
        runner.save(root / result.task / "result.json", result.record())
    runner.save(root / "complete.json", dict(fixture=True, setup_s=3.0, server_start_s=5.0,
                                            **runner.summary(results, 180.0)))
    return root


def report(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, runner.__file__, root, "--report"], cwd=root.parent,
                          env={"CODEMODE_XSH": os.environ["CODEMODE_XSH"]},
                          capture_output=True, text=True, timeout=10)


def test_report_rejects_premature_call_limit(records: Path) -> None:
    path = records / Task.SAVE / "result.json"
    runner.save(path, json.loads(path.read_bytes()) | dict(outcome="call_limit"))
    assert "short of the call limit" in report(records).stderr


def test_report_adaptive_budget(records: Path) -> None:
    file = records / "plan.json"
    plan = json.loads(file.read_bytes()) | dict(lanes=1, grace=2, max_tokens=4096)
    runner.save(file, plan)
    start = 8.0
    for task in plan["tasks"]:
        target = records / task / "result.json"
        ticket = json.loads(target.read_bytes()) | dict(lane=1, start_s=start)
        start += ticket["total_s"]
        runner.save(target, ticket)
    last = json.loads(target.read_bytes()) | dict(outcome="call_limit")
    last["calls"] = [dict(output=0, reasoning=0)] * 13
    runner.save(target, last)
    result = report(records)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["config"]["budget"] == dict(calls=12, grace=2, max_tokens=4096)
    assert data["tasks"][2]["calls"] == 13
    runner.save(target, last | dict(calls=last["calls"] + last["calls"][:2]))
    assert "inconsistent task or call counts" in report(records).stderr
    runner.save(target, last | dict(calls=last["calls"][:11]))
    assert "short of the call limit" in report(records).stderr


def test_report_parallel_times(records: Path) -> None:
    plan = records / "plan.json"
    runner.save(plan, json.loads(plan.read_bytes()) | dict(lanes=2, models=link.INT4.pins))
    summary = records / "complete.json"
    runner.save(summary, json.loads(summary.read_bytes()) | dict(wall_s=15.0, verified_per_hour=240.0))
    for task, lane, start in [(Task.CHILD, 1, 8.0), (Task.TREE, 2, 8.0), (Task.SAVE, 1, 12.0)]:
        target = records / task / "result.json"
        runner.save(target, json.loads(target.read_bytes()) | dict(lane=lane, start_s=start))
    result = report(records)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["summary"]["verified_per_hour"] == 240.0
    assert data["timing"]["active_s"] == 5
    assert data["timing"]["recorded_output_per_active_s"] == 16 / 5
    assert data["timing"]["recorded_output_per_wall_s"] == 16 / 15
    assert data["timing"]["agents"][0] == dict(task=Task.CHILD, lane=1, start_s=8,
                                              recorded_output_per_s=16 / 3, first_output_s=[])
    first = records / Task.CHILD / "result.json"
    ticket = json.loads(first.read_bytes())
    ticket["calls"][0].update(first_output_s=0.05, seconds=0.3)
    runner.save(first, ticket)
    assert json.loads(report(records).stdout)["timing"]["agents"][0]["first_output_s"] == [0.05]
    ticket["calls"][0]["first_output_s"] = 0.31
    runner.save(first, ticket)
    assert "first output timing" in report(records).stderr
    ticket["calls"][0]["first_output_s"] = 0.01
    runner.save(first, ticket)
    row = records / Task.SAVE / "result.json"
    for lane, start in [(2, 12.0), (1, 11.9), (1, 14.1), (3, 12.0), (1, None)]:
        runner.save(row, json.loads(row.read_bytes()) | dict(lane=lane, start_s=start))
        assert report(records).returncode != 0


def test_report_read_only(records: Path) -> None:
    before = {p: p.read_bytes() for p in records.rglob("*") if p.is_file()}
    result = report(records)
    assert result.returncode == 0 and not result.stderr, result.stderr
    [line] = result.stdout.splitlines()
    data = json.loads(line)
    assert data["summary"] == json.loads(before[records / "complete.json"])
    assert data["summary"]["verified_per_hour"] == 20
    assert data["summary"]["unobserved"] == 1 and data["summary"]["missing_output"] == 1
    assert data["summary"]["missing_reasoning"] == 2 and data["summary"]["output"] == 16
    assert data["config"]["tools"] is None and data["config"]["guide"] == CONTROL.guide
    assert "unreported" not in line and "never execute" not in line
    delivered, timeout, missing = data["tasks"]
    assert delivered["source"] == "returncode/solution.xsh" and delivered["patch"] == "returncode/proposal.patch"
    assert delivered["first_correct_s"] == 2 and delivered["max_prompt"] == 90
    assert timeout["first_observed_pass"] and not timeout["accepted"] and timeout["source"] is None
    assert missing["first_observed_pass"] is None and missing["first_correct_s"] is None
    assert {p: p.read_bytes() for p in records.rglob("*") if p.is_file()} == before
    file = records / Task.CHILD / "result.json"
    old = json.loads(file.read_bytes())
    del old["proposal_sha256"]
    runner.save(file, old)
    assert json.loads(report(records).stdout)["tasks"][0]["patch"] is None


@pytest.mark.parametrize("track", [GUIDANCE, BINDING, PAIRED], ids=["guidance", "binding", "paired"])
def test_report_guidance_track(records: Path, track: Track) -> None:
    file = records / "plan.json"
    plan = json.loads(file.read_bytes()) | asdict(track) | {"tools": "lint"}
    runner.save(file, plan)
    config = json.loads(report(records).stdout)["config"]
    assert config["tools"] == "lint"
    assert {key: config[key] for key in asdict(track)} == asdict(track)


@pytest.mark.parametrize(("problem", "diagnostic"), [
    ("incomplete", "complete.json"), ("duplicate", "duplicate task"), ("unknown", "unknown or duplicate"),
    ("track", "unknown XSH development track"),
    ("grade", "grade disagrees"), ("total", "queue totals disagree"), ("rate", "inconsistent throughput"),
    ("time", "inconsistent queue wall time"), ("charge", "invalid token counts"),
    ("excess", "invalid token counts"), ("final", "multiple final edits"),
    ("source", "source differs"), ("link", "source differs"), ("patch", "proposal differs"),
])
def test_report_rejects_inconsistent_records(records: Path, problem: str, diagnostic: str) -> None:
    stage = records / Task.CHILD
    if problem == "incomplete":
        (records / "complete.json").unlink()
    elif problem == "track":
        file = records / "plan.json"
        plan = json.loads(file.read_bytes())
        plan["guide"] = GUIDANCE.guide
        runner.save(file, plan)
    elif problem == "link":
        source = stage / "solution.xsh"
        source.symlink_to(source.rename(records / "original"))
    elif problem in ("source", "patch"):
        (stage / ("solution.xsh" if problem == "source" else "proposal.patch")).write_text("changed")
    elif problem in ("duplicate", "unknown"):
        file = records / "plan.json"
        plan = json.loads(file.read_bytes())
        plan["tasks"][1] = Task.CHILD if problem == "duplicate" else "../elsewhere"
        runner.save(file, plan)
    elif problem in ("total", "rate", "time"):
        file = records / "complete.json"
        summary = json.loads(file.read_bytes())
        if problem == "total":
            summary["verified"] = 0
        elif problem == "rate":
            summary["verified_per_hour"] = 0.0
        else:
            summary["wall_s"] = 1.0
        runner.save(file, summary)
    else:
        file = stage / "result.json"
        ticket = json.loads(file.read_bytes())
        if problem == "grade":
            ticket["edits"][1]["accepted"] = False
        elif problem == "final":
            ticket["edits"][0]["final"] = True
        else:
            ticket["calls"][0]["output"] = -1 if problem == "charge" else link.INT4.budget.tokens + 1
        runner.save(file, ticket)
    result = report(records)
    assert result.returncode == 1 and not result.stdout and diagnostic in result.stderr, result


@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM])
def test_real_interrupt_reaps_preparation(tmp_path: Path, sig: int) -> None:
    out = tmp_path / "records"
    script = tmp_path / "bench/codemode/guest/prepare.xsh"
    script.parent.mkdir(parents=True)
    script.write_text("import os, signal\nprint(os.getpid(), flush=True)\nsignal.pause()\n")
    start = "import autonomy; autonomy.verify_track = lambda *args: ''; autonomy.main()"
    env = os.environ | dict(BUILDLIB_VM=".", GUEST_KERNEL=".", FX_GUEST_BIN=".",
                            CODEMODE_ROOT=str(tmp_path), CODEMODE_XSH=sys.executable,
                            CODEMODE_MODULE_REVISION=CONTROL.module_revision, CODEMODE_HARNESS_REVISION=CONTROL.harness,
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
