import http.server
import json
import os
import sys
import threading
import time

import pytest

import gate


def py(code: str):
    return lambda context: [sys.executable, "-c", code]


def fixture_gates(tmp_path):
    pid_file = tmp_path / "child.pid"
    spawn_child = (f"import subprocess, pathlib; p = subprocess.Popen(['/bin/sleep', '60']); "
                   f"pathlib.Path({str(pid_file)!r}).write_text(str(p.pid))")
    return pid_file, (
        gate.Gate("ok", "edit", 10, False, "", py("pass")),
        gate.Gate("broken", "edit", 10, False, "", py("raise SystemExit(3)")),
        gate.Gate("hangs", "change", 1, False, "", py(spawn_child + "; import time; time.sleep(60)")),
        gate.Gate("leaks", "change", 10, False, "", py(spawn_child)),
        gate.Gate("probe", "change", 10, True, "", py("pass")),
        gate.Gate("soak", "full", 10, False, "", py("pass")),
    )


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def wait_dead(pid: int) -> bool:
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if not alive(pid):
            return True
        time.sleep(0.05)
    return False


@pytest.mark.parametrize("selectors, authorized, message", [
    ([], [], "no gates selected"),
    (["nonsense"], [], "unknown selector"),
    (["full"], [], "not selectable"),
    (["soak"], [], "need --authorize-full"),
    (["ok"], ["soak"], "not selected"),
    (["ok"], ["ok"], "not a Full gate"),
])
def test_selection_rejects_empty_unknown_and_unauthorized_full(tmp_path, selectors, authorized, message):
    _, gates = fixture_gates(tmp_path)
    with pytest.raises(gate.SelectionError, match=message):
        gate.select(gates, selectors, authorized)


def test_tier_selectors_never_reach_full_gates_and_named_authority_does(tmp_path):
    _, gates = fixture_gates(tmp_path)
    assert [g.name for g in gate.select(gates, ["edit", "change", "ok"], [])] == \
        ["ok", "broken", "hangs", "leaks", "probe"]
    assert [g.name for g in gate.select(gates, ["soak"], ["soak"])] == ["soak"]


def test_shipped_registry_keeps_full_gates_out_of_every_tier_selector():
    selected = gate.select(gate.GATES, sorted(gate.SELECTABLE_TIERS), [])
    assert selected and all(g.tier != "full" for g in selected)
    assert any(g.tier == "full" for g in gate.GATES)


def test_plan_and_rejected_runs_touch_nothing(tmp_path, capsys):
    pid_file, gates = fixture_gates(tmp_path)
    log_root = tmp_path / "logs"
    assert gate.main(["plan", "leaks", "ok"], gates=gates, log_root=log_root) == 0
    with pytest.raises(SystemExit) as rejected:
        gate.main(["run", "ok", "soak"], gates=gates, log_root=log_root)
    assert rejected.value.code == 2
    assert not log_root.exists() and not pid_file.exists()
    planned = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [row.get("gate") for row in planned[:2]] == ["leaks", "ok"]


def test_timeout_is_nonpass_and_kills_the_whole_process_group(tmp_path):
    pid_file, gates = fixture_gates(tmp_path)
    result = gate.run_gate(gates[2], gate.Context("m", "l", "u"), tmp_path)
    assert result["status"] == "timeout"
    assert wait_dead(int(pid_file.read_text()))


def test_process_left_behind_is_nonpass_and_cleaned_up(tmp_path):
    pid_file, gates = fixture_gates(tmp_path)
    result = gate.run_gate(gates[3], gate.Context("m", "l", "u"), tmp_path)
    assert (result["status"], result["exit_code"]) == ("leaked", 0)
    assert wait_dead(int(pid_file.read_text()))


def serve_models(models: list[str]):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({"data": [{"id": m} for m in models]}).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


@pytest.mark.parametrize("served, expected", [(None, "blocked"), (["other"], "blocked"), (["m"], "pass")])
def test_server_gates_run_only_when_the_model_is_served(tmp_path, capsys, served, expected):
    _, gates = fixture_gates(tmp_path)
    server = serve_models(served) if served is not None else None
    port = server.server_address[1] if server else 9
    try:
        code = gate.main(["run", "ok", "probe", "--model", "m", "--url", f"http://127.0.0.1:{port}/v1"],
                         gates=gates, log_root=tmp_path / "logs")
    finally:
        if server:
            server.shutdown()
    rows = {row.get("gate", row.get("event")): row
            for row in map(json.loads, capsys.readouterr().out.splitlines())}
    assert (rows["ok"]["status"], rows["probe"]["status"]) == ("pass", expected)
    assert code == (0 if expected == "pass" else 1)


def test_one_failing_gate_fails_the_run_but_later_gates_still_run(tmp_path, capsys):
    _, gates = fixture_gates(tmp_path)
    assert gate.main(["run", "broken", "ok"], gates=gates, log_root=tmp_path / "logs") == 1
    rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [(r["gate"], r["status"], r["exit_code"]) for r in rows[1:3]] == [("broken", "fail", 3), ("ok", "pass", 0)]
    assert rows[-1]["nonpass"] == ["broken"]


def test_sigint_terminates_active_gate_and_dies_by_signal(tmp_path):
    import signal
    import subprocess
    proc = subprocess.Popen(
        [sys.executable, str(gate.REPO / "lab" / "gate.py"), "run", "lab-unit"],
        cwd=gate.REPO,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    time.sleep(0.5)
    proc.send_signal(signal.SIGINT)
    _, err = proc.communicate(timeout=10)
    assert proc.returncode == -signal.SIGINT
    assert "interrupted by signal" in err


@pytest.mark.parametrize("change", [{"ac_watts": 30}, {"on_ac": False}, {"thermal_clear": False}, {"gpu_percent": 35},
                                    {"gpu_percent": None}, {"battery_percent": None}, {"battery_percent": 79}])
def test_contaminated_measurement_is_still_a_functional_pass(change, tmp_path, monkeypatch, capsys):
    clean = dict(ac_watts=60, on_ac=True, battery_percent=80, gpu_percent=0,
                 thermal_clear=True)
    assert gate.timing_valid(clean)
    samples = iter([clean, clean, clean | change])
    monkeypatch.setattr(gate, "sample_host", lambda: next(samples))
    monkeypatch.setattr(gate, "serving_models", lambda url: ["m"])
    _, gates = fixture_gates(tmp_path)
    assert gate.run_selected([gates[4]], gate.Context("m", "test", "u"), tmp_path) == 0
    assert json.loads(capsys.readouterr().out.splitlines()[1])["perf_valid"] is False


def test_coding_requires_independent_acceptance(tmp_path, monkeypatch):
    import argparse
    import coding
    full, = gate.select(gate.GATES, ["coding-all"], ["coding-all"])
    assert "--require-all" in full.argv(gate.Context("m", "test", gate.DEFAULT_URL))
    monkeypatch.setattr(coding, "WORK", tmp_path)
    monkeypatch.setattr(coding, "SPEC", {"tasks": [{"id": "m", "role": "mechanic"},
                                                  {"id": "s", "role": "scout", "rubric": []}]})
    monkeypatch.setattr(coding, "grade_mechanic", lambda *args: {"accepted": True})
    args = argparse.Namespace(run_id="test", require_all=True)
    root = tmp_path / "runs/test"
    for key in ("m", "s"):
        (root / key).mkdir(parents=True)
        (root / key / "result.json").write_text(json.dumps(dict(task=key, timed_out=False, cancelled=False,
                                                               returncode=0, final_text="")))
        assert coding.cmd_grade(args) == 1
    (root / "grades-manual.json").write_text('{"s":{"accepted":true},"m":{"accepted":true}}')
    assert coding.cmd_grade(args) == 0
    monkeypatch.setattr(coding, "grade_mechanic", lambda *args: {"accepted": False})
    assert coding.cmd_grade(args) == 1


def test_stream_delivery_gaps(monkeypatch):
    import io
    import serve_probe
    chunk = b'data: {"choices":[{"delta":{"content":"word"}}]}\n'
    body = chunk * 3 + b'data: {"usage":{"prompt_tokens":12,"completion_tokens":5}}\ndata: [DONE]\n'
    monkeypatch.setattr(serve_probe.urllib.request, "urlopen", lambda *a, **kw: io.BytesIO(body))
    ticks = iter([0, 1, 1.01, 1.09, 1.1])
    monkeypatch.setattr(serve_probe, "time", type("Clock", (), {"monotonic": ticks.__next__}))
    row = serve_probe.stream("http://localhost", "m", [], 5, {})
    assert (row["chunks"], row["gap_p95_ms"], row["gap_max_ms"]) == (3, 80, 80)


@pytest.mark.parametrize("long_first", [1.2, 3.0])
def test_scheduler_requires_overlap(long_first, monkeypatch):
    import serve_probe
    def stream(url, model, messages, limit, kwargs, started):
        if started:
            started.set()
            start, first = 1, long_first
        elif not seen:
            seen.append(True)
            start, first = 0, 0.1
        else:
            start, first = 1.5, 3.1
        return dict(started=start, first=first, chunks=2, text="ok")
    seen = []
    monkeypatch.setattr(serve_probe, "stream", stream)
    if long_first < 1.5:
        with pytest.raises(RuntimeError, match="missed"):
            serve_probe.scheduler("u", "m", "source", "test")
    else:
        result = serve_probe.scheduler("u", "m", "source", "test")
        assert result["short_ttft_delta_ms"] == 1500
        assert result["short_first_before_long"] is False


def test_host_adapter_rejects_discharging_throttled_and_unknown_samples():
    ac = " Wattage = 60W\n Current = 3000mA"
    batt = "Now drawing from 'AC Power'\n -InternalBattery-0 80%; AC attached; not charging present: true"
    therm = ("Note: No thermal warning level has been recorded\n"
             "Note: No performance warning level has been recorded\n"
             "Note: No CPU power status has been recorded\n")
    gpu = '{"Device Utilization %"=1}'
    assert gate.timing_valid(gate.parse_host(ac, batt, therm, gpu))
    for value in ("discharging", "unknown"):
        assert not gate.timing_valid(gate.parse_host(ac, batt.replace("AC attached", value), therm, gpu))
    assert not gate.timing_valid(gate.parse_host(ac, batt, therm + "CPU_Speed_Limit = 60", gpu))
    assert not gate.timing_valid(gate.parse_host(ac, batt, therm, "unavailable"))


def test_scheduler_interrupt_does_not_wait_for_prefill(monkeypatch):
    import serve_probe
    release = threading.Event()
    finished = threading.Event()
    calls = []
    def stream(url, model, messages, limit, kwargs, started):
        if started:
            started.set()
            release.wait(5)
            finished.set()
            return {}
        if calls:
            raise KeyboardInterrupt
        calls.append(True)
        return {}
    monkeypatch.setattr(serve_probe, "stream", stream)
    try:
        with pytest.raises(KeyboardInterrupt):
            serve_probe.scheduler("u", "m", "source", "test")
        assert not finished.is_set()
    finally:
        release.set()
        assert finished.wait(2)


def test_coding_run_propagates_grading_failure_with_normal_signal_handlers(tmp_path, monkeypatch):
    import argparse
    import signal
    import coding
    handlers = {sig: signal.getsignal(sig) for sig in (signal.SIGINT, signal.SIGTERM)}
    monkeypatch.setattr(coding, "WORK", tmp_path)
    monkeypatch.setattr(coding, "STOP", threading.Event())
    monkeypatch.setattr(coding, "agent_dir", lambda *args: tmp_path)
    monkeypatch.setattr(coding, "sample_memory", lambda *args: None)
    monkeypatch.setattr(coding, "run_task", lambda *args: {"returncode": 0})
    def reject(args):
        assert all(signal.getsignal(sig) == handler for sig, handler in handlers.items())
        assert (tmp_path / "runs" / args.run_id / "agents.json").is_file()
        return 1
    monkeypatch.setattr(coding, "cmd_grade", reject)
    args = argparse.Namespace(run_id="test", require_all=True, model="m", context=100, max_tokens=10,
                              tasks=None, reverse=False, lanes=1)
    assert coding.cmd_run(args) == 1


@pytest.mark.parametrize("script,argv", [
    ("gate.py", ["run", "coding-all", "--authorize-full", "coding-all"]),
    ("coding.py", ["run", "trial", "--model", "local"]),
    ("coding.py", ["grade", "trial"]),
    ("shck_coding.py", ["run", "trial", "--model", "local"]),
    ("shck_coding.py", ["grade", "trial"]),
    ("lab.py", ["probe"]),
    ("lab.py", ["benchmark", "--concurrency", "2", "--repetition", "1", "--run-id", "trial", "--profile", "low"]),
    ("lab.py", ["regrade", "trial"]),
])
def test_historical_evaluators_refuse_host_execution(script: str, argv: list[str]) -> None:
    import subprocess

    result = subprocess.run([sys.executable, gate.REPO / "lab" / script, *argv], capture_output=True, text=True)
    assert result.returncode == 2
    assert "lacks containment" in result.stderr
