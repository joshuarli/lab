import http.server
import json
import os
import shlex
import shutil
import threading
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

import coding
import guest_inference
import lab


def test_interrupted_fx_usage_is_the_last_complete_snapshot(tmp_path):
    session = tmp_path / "sessions/v2/abc_12-X"
    session.mkdir(parents=True)
    (session / "log.jsonl").write_text(
        '{"kind":"set","key":"usage","value":{"input_tokens":2,"output_tokens":1}}\n'
        '{"kind":"set","key":"usage","value":{"input_tokens":8,"output_tokens":5,'
        '"cache_read_tokens":3,"cache_write_tokens":null}}\n'
        '{"kind":"set","key":"usage","value":null}\n'
        '{"kind":"set","key":"usage","value":{"output_tokens":-2}}\n'
        '{"kind":"set","key":"usage","value":'
    )
    events = tmp_path / "fx.jsonl"
    start = '{"type":"turn_start","session_id":"abc_12-X","_t":1}\n'
    events.write_text(start)
    result = coding.parse_events(events, tmp_path)
    assert result["usage"] == {"input": 8, "output": 5, "cacheRead": 3, "cacheWrite": 0}
    assert result["usage_partial"]
    assert not result["stop_reasons"] and not result["final_text"]
    events.write_text(start + '{"type":"result","usage":{"output_tokens":null},"error":"cancelled"}\n')
    result = coding.parse_events(events, tmp_path)
    assert result["usage_partial"] and result["usage"]["output"] == 5
    events.write_text(start + '{"type":"result","usage":{"output_tokens":9},"_t":3}\n')
    result = coding.parse_events(events, tmp_path)
    assert result["usage"]["output"] == 9
    assert not result["usage_partial"]


@pytest.mark.parametrize("session_id", ["missing", "../outside", None])
def test_missing_fx_usage_is_incomplete(tmp_path, session_id):
    (tmp_path / "sessions/v2").mkdir(parents=True)
    outside = tmp_path / "sessions/outside"
    outside.mkdir()
    (outside / "log.jsonl").write_text('{"kind":"set","key":"usage","value":{"output_tokens":77}}')
    events = tmp_path / "fx.jsonl"
    events.write_text(json.dumps({"type": "turn_start", "session_id": session_id}))
    result = coding.parse_events(events, tmp_path)
    assert result["usage_partial"] and result["usage"]["output"] == 0


def test_local_checkpoint_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fx = lab.read_json(lab.REPO / "fx/settings.json")
    native = guest_inference.OQ4E
    assert fx["provider"] == "omlx"
    assert lab.MODEL_ID == native.name
    assert fx["models"] == {"omlx": native.name, "neutrino": guest_inference.NEUTRINO.name}
    assert native.pins == {lab.MODEL_ID: lab.PINS["model_revision"]}
    assert guest_inference.OQ4E_DFLASH.pins == {**native.pins, lab.DRAFT_DIR.name: lab.PINS["draft_revision"]}
    assert list(fx["providers"]["omlx"]["model_metadata"]) == [native.name]
    metadata = fx["providers"]["omlx"]["model_metadata"][native.name]
    monkeypatch.setattr(lab, "ROOT", tmp_path)
    lab.configure_omlx(lab.PROFILES["low"])
    settings = lab.read_json(tmp_path / "omlx-state" / "model_settings.json")
    assert settings["version"] == 4
    target = settings["models"][lab.MODEL_ID]
    assert target["trust_remote_code"] is False and target["skip_vision_encoder"] is True
    assert target["max_context_window"] == metadata["context_window"] == native.context
    assert target["max_tokens"] == metadata["max_output_tokens"] == 16384
    assert not target["dflash_enabled"] and target["dflash_draft_model"] == str(lab.DRAFT_DIR)
    lab.configure_omlx(lab.PROFILES["low-dflash"])
    speculative = lab.read_json(tmp_path / "omlx-state" / "model_settings.json")
    assert speculative["models"][native.name]["dflash_enabled"] is True


@pytest.mark.parametrize(("models", "expected"), [([lab.MODEL_ID], 0), (["other"], 1), ([], 1)])
def test_serve_rejects_an_unrelated_listener(tmp_path: Path, models: list[str], expected: int) -> None:
    state = tmp_path / ".omlx"
    state.mkdir()
    (state / "serve.pid").write_text("42\n")
    probe = tmp_path / "python3"
    probe.write_text('#!/bin/sh\n[ "$2" = listener ] && [ "$3" = 42 ] && echo owned\n')
    probe.chmod(0o700)
    curl = tmp_path / "curl"
    curl.write_text('#!/bin/sh\nprintf "%s\\n" "$INVENTORY"\n')
    curl.chmod(0o700)
    inventory = json.dumps({"data": [{"id": name} for name in models]})
    env = dict(PATH=f"{tmp_path}:{os.environ['PATH']}", HOME=str(tmp_path), INVENTORY=inventory)
    result = subprocess.run([lab.REPO / "bin/serve"], env=env, text=True, capture_output=True, timeout=5)
    assert result.returncode == expected
    assert lab.MODEL_ID in (result.stderr if expected else result.stdout)
    assert (state / "serve.pid").read_text() == "42\n"


@pytest.mark.parametrize("launcher", ["serve", "status"])
def test_foreign_listener_gets_no_http_request(tmp_path: Path, launcher: str) -> None:
    probe = tmp_path / "python3"
    probe.write_text('#!/bin/sh\n[ "$2" = listener ] && echo "unmanaged listener" >&2\nexit 1\n')
    probe.chmod(0o700)
    curl = tmp_path / "curl"
    curl.write_text('#!/bin/sh\ntouch "$HOME/request"\n')
    curl.chmod(0o700)
    env = dict(PATH=f"{tmp_path}:{os.environ['PATH']}", HOME=str(tmp_path))
    result = subprocess.run([lab.REPO / "bin" / launcher], env=env, text=True, capture_output=True, timeout=5)
    assert result.returncode == 1 and "unmanaged listener" in result.stderr
    assert not (tmp_path / "request").exists()
    assert not (tmp_path / ".omlx").exists()


def test_fx_attempt_does_not_wait_on_the_runner_stdin(tmp_path, monkeypatch):
    fake = tmp_path / "fx"
    fake.write_text("#!/bin/sh\ncat >/dev/null\necho '{\"type\":\"turn_start\"}'\n")
    fake.chmod(0o755)
    monkeypatch.setattr(lab, "FX", fake)
    read_end, write_end = os.pipe()
    saved = os.dup(0)
    os.dup2(read_end, 0)
    try:
        result = lab.run_fx("scout", 1, lab.PROFILES["baseline"], tmp_path, "prompt", tmp_path / "out", timeout_s=5)
    finally:
        os.dup2(saved, 0)
        for fd in (saved, read_end, write_end):
            os.close(fd)
    assert (result["timed_out"], result["turn_starts"]) == (False, 1)


def test_stop_handles_a_server_started_by_the_same_process(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "RUN", tmp_path)
    server = subprocess.Popen(["/bin/sleep", "60"], start_new_session=True)
    (tmp_path / "server.pid").write_text(f"{server.pid}\n")
    assert lab.cmd_stop(None) == 0
    assert not (tmp_path / "server.pid").exists()


def test_analysis_never_pools_a_labelled_adjustment_into_primary_conditions(tmp_path, monkeypatch):
    for run_id, accepted, throughput in (("primary", True, 30.0), ("adjust", False, 10.0)):
        condition = tmp_path / "results" / run_id / "rep1" / "c2"
        (condition / "attempts" / "s").mkdir(parents=True)
        (condition / "attempts" / "s" / "fx.jsonl").write_text("")
        (condition / "monitor.jsonl").write_text("")
        (condition / "server.log").write_text("")
        lab.write_json(condition / "results.json", {
            "run_id": run_id, "repetition": 1, "concurrency": 2, "verified_tasks_per_hour": throughput, "wall_start": 0.0,
            "batch_elapsed_seconds": 1.0, "agent_loop_elapsed_seconds": 1.0,
            "attempts": {"s": {"task": {"role": "scout"}, "outdir": str(tmp_path / "moved-checkout" / "attempts" / "s"),
                               "fx": {"elapsed": 1.0, "dispatch_offset": 0.0}}},
            "evaluations": {"s": {"accepted": accepted}}})
    monkeypatch.setattr(lab, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(lab, "ROOT", tmp_path)
    lab.cmd_analyze(None)
    runs = lab.read_json(tmp_path / "analysis" / "summary.json")["runs"]
    primary = runs["primary"]["conditions"]["2"]
    assert (primary["accepted"], primary["total"], primary["mean_verified_tasks_per_hour"]) == (1, 1, 30.0)
    assert runs["adjust"]["conditions"]["2"]["accepted"] == 0


def test_pool_jobs_reject_an_unknown_role_before_anything_runs(tmp_path):
    jobs = tmp_path / "jobs.tsv"
    jobs.write_text(f"# comment\nscout\t{tmp_path}\tfind it\nplanner\t{tmp_path}\tplan\n")
    with pytest.raises(lab.UsageError, match="jobs.tsv:3"):
        lab.read_jobs(jobs)


INTERRUPT_HARNESS = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import lab
tmp = Path(sys.argv[2])
lab.FX, lab.ROOT, lab.WORK = tmp / "fx", tmp / "root", tmp / "work"
lab.server_pid = lambda: 1
lab.serving_profile = lambda: ("baseline", lab.PROFILES["baseline"])
sys.argv = ["lab", "pool", str(tmp / "jobs.tsv"), "--concurrency", "1"]
raise SystemExit(lab.main())
"""


def test_interrupt_stops_the_running_agent_and_starts_no_further_job(tmp_path):
    fake = tmp_path / "fx"
    fake.write_text(f"#!/bin/sh\necho $$ >> '{tmp_path}/started'\nexec sleep 60\n")
    fake.chmod(0o755)
    (tmp_path / "jobs.tsv").write_text(f"scout\t{tmp_path}\tone\nscout\t{tmp_path}\ttwo\n")
    runner = subprocess.Popen([sys.executable, "-c", INTERRUPT_HARNESS, str(Path(lab.__file__).parent), str(tmp_path)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    started = tmp_path / "started"
    deadline = time.monotonic() + 20
    while not (started.exists() and started.read_text().strip()) and time.monotonic() < deadline:
        time.sleep(0.05)
    runner.send_signal(signal.SIGINT)
    _, stderr = runner.communicate(timeout=20)
    agents = [int(line) for line in started.read_text().split()]
    assert runner.returncode == -signal.SIGINT, stderr
    assert "interrupted" in stderr and "Traceback" not in stderr
    assert len(agents) == 1
    with pytest.raises(ProcessLookupError):
        os.kill(agents[0], 0)


def test_a_dead_server_fails_the_condition_with_its_reason(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(lab, "WORKSPACES", tmp_path / "workspaces")
    monkeypatch.setattr(lab, "server_pid", lambda: None)
    monkeypatch.setattr(lab, "monitor_system", lambda stop, path: stop.wait())
    with pytest.raises(RuntimeError, match="serving process died"):
        lab.run_condition(2, 1, "dead", lab.PROFILES["baseline"])


def test_every_documented_example_parses():
    parser = lab.build_parser()
    for command in lab.COMMANDS:
        assert parser.parse_args(shlex.split(command.example)[1:]).command == command.name


def test_bare_invocation_prints_help_and_a_bad_jobs_file_is_a_usage_error(tmp_path):
    script = str(Path(lab.__file__))
    bare = subprocess.run([sys.executable, script], capture_output=True, text=True)
    missing = subprocess.run([sys.executable, script, "pool", str(tmp_path / "none.tsv")], capture_output=True, text=True)
    assert bare.returncode == 0 and "lab pool jobs.tsv" in bare.stdout
    assert missing.returncode == 2 and "Traceback" not in missing.stderr


class CapturingServer(http.server.ThreadingHTTPServer):
    bodies: list[dict]


class Capture(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.bodies.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        chunks = [
            {"id": "c", "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {"role": "assistant", "content": "ok"}, "finish_reason": None}]},
            {"id": "c", "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}},
        ]
        for chunk in chunks:
            self.wfile.write(b"data: " + json.dumps(chunk).encode() + b"\n\n")
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, *args):
        pass


@pytest.mark.parametrize(("profile", "role", "kwargs"), [
    ("baseline", "mechanic", {"enable_thinking": True, "preserve_thinking": True}),
    ("low", "mechanic", {"enable_thinking": True, "preserve_thinking": True, "reasoning_effort": "low"}),
    ("low-scout-nothink", "scout", {"enable_thinking": False, "preserve_thinking": True}),
])
def test_pinned_fx_sends_the_profile_reasoning_controls(tmp_path, monkeypatch, profile, role, kwargs):
    server = CapturingServer(("127.0.0.1", 0), Capture)
    server.bodies = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(lab, "BASE_URL", f"http://127.0.0.1:{server.server_address[1]}/v1")
    monkeypatch.setattr(lab, "ROOT", tmp_path)
    monkeypatch.setattr(lab, "WORK", tmp_path / "work")
    lab.write_fx_agents(lab.PROFILES[profile], workers=1)
    try:
        lab.run_fx(role, 1, lab.PROFILES[profile], tmp_path, "say hi", tmp_path / "out", timeout_s=60)
    finally:
        server.shutdown()
    body = server.bodies[0]
    assert body["chat_template_kwargs"] == kwargs
    assert (body["temperature"], body["top_p"], body["top_k"], body["max_tokens"]) == (1, 0.95, 20, 16384)
    assert "thinking_budget" not in body


def test_a_drifted_fx_install_refuses_to_start(tmp_path, monkeypatch):
    fake = tmp_path / "fx"
    fake.write_text("#!/bin/sh\necho 9.9.9\n")
    fake.chmod(0o755)
    monkeypatch.setattr(lab, "FX", fake)
    with pytest.raises(lab.UsageError, match="pins FX"):
        lab.verify_stack()


@pytest.mark.parametrize(("role", "effort", "tools"), [
    ("scout", "low", ["read_file", "glob_files", "grep_files"]),
    ("worker", "high", ["read_file", "glob_files", "grep_files", "shell", "edit_file", "write_file"]),
])
def test_shipped_fx_config_sends_the_local_contract(tmp_path, role, effort, tools):
    server = CapturingServer(("127.0.0.1", 0), Capture)
    server.bodies = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    fxhome = tmp_path / "fx"
    shutil.copytree(Path(lab.__file__).parent.parent / "fx", fxhome)
    settings_path = fxhome / "settings.json"
    settings = json.loads(settings_path.read_text())
    settings["providers"]["omlx"]["base_url"] = f"http://127.0.0.1:{server.server_address[1]}/v1"
    settings_path.write_text(json.dumps(settings))
    try:
        result = subprocess.run(
            [str(lab.FX), "--profile", role, "ask", "--no-save", "--json", "--stream-events", "say hi"],
            cwd=tmp_path, env=dict(os.environ, FX_HOME=str(fxhome)),
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
    finally:
        server.shutdown()
    assert result.returncode == 0, result.stderr
    body = server.bodies[0]
    assert body["model"] == lab.MODEL_ID
    assert sorted(tool["function"]["name"] for tool in body["tools"]) == sorted(tools)
    assert body["chat_template_kwargs"] == {
        "enable_thinking": True, "preserve_thinking": True, "reasoning_effort": effort}
    assert (body["temperature"], body["top_p"], body["top_k"], body["max_tokens"]) == (1, 0.95, 20, 16384)
