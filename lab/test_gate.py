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
