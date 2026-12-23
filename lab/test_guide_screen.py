import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

import autonomy
import guest_inference as inference
import guide_screen
import pytest


@pytest.fixture
def driver(tmp_path, monkeypatch):
    events = []

    @asynccontextmanager
    async def serving(root, model, archive):
        events.append(("start", model.name, archive))
        try:
            yield
        finally:
            events.append(("stop",))

    monkeypatch.setattr(autonomy, "serving", serving)
    script = tmp_path / "xsh/bench/codemode/codemode"
    script.parent.mkdir(parents=True)
    script.write_text('#!/bin/sh\nprintf \'%s\\n\' "$CODEMODE_OMLX" "$@" > "$ARGS"\nexit "$STATUS"\n')
    script.chmod(0o700)
    monkeypatch.setenv("CODEMODE_ROOT", str(tmp_path / "xsh"))
    monkeypatch.setenv("ARGS", str(tmp_path / "args"))
    (tmp_path / "guides").mkdir()
    return events


def run(tmp_path, tasks):
    asyncio.run(guide_screen.screen(tmp_path / "out", tmp_path / "splash.tgz", "pre3", tmp_path / "guides", tasks))


def test_screen_runs_the_trials_against_the_dedicated_server(tmp_path, driver, monkeypatch):
    monkeypatch.setenv("STATUS", "0")
    run(tmp_path, ["pre3-job-dag"])
    assert (tmp_path / "args").read_text().splitlines() == [
        "http://127.0.0.1:18124", "omlx", str(tmp_path / "out/trials"), "Muse-Glimmer-1.5-30B-INT4", "pre3",
        str(tmp_path / "guides"), "pre3-job-dag",
    ]
    assert driver == [("start", inference.INT4.name, tmp_path / "splash.tgz"), ("stop",)]
    assert set(json.loads((tmp_path / "out/complete.json").read_text())) == {"server_start_s", "wall_s"}


def test_failed_trials_stop_the_server_and_leave_the_screen_incomplete(tmp_path, driver, monkeypatch):
    monkeypatch.setenv("STATUS", "3")
    with pytest.raises(RuntimeError, match="exit status 3"):
        run(tmp_path, [])
    assert driver[-1] == ("stop",)
    assert not (tmp_path / "out/complete.json").exists()


@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM])
def test_a_signal_stops_the_trials_and_the_server_before_dying_by_it(tmp_path, driver, sig):
    script = tmp_path / "xsh/bench/codemode/codemode"
    script.write_text("#!/bin/sh\necho $$ >&2\nexec sleep 60\n")
    start = """
import contextlib, autonomy, guide_screen
@contextlib.asynccontextmanager
async def serving(root, model, archive):
    try:
        yield
    finally:
        (root / "stopped").touch()
autonomy.serving = serving
guide_screen.main()
"""
    out = tmp_path / "out"
    env = os.environ | dict(PYTHONPATH=str(Path(guide_screen.__file__).parent))
    with subprocess.Popen([sys.executable, "-c", start, out, "--int4", "splash.tgz", "--guides", tmp_path / "guides"],
                          env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        assert proc.stderr is not None
        trials = int(proc.stderr.readline())
        proc.send_signal(sig)
        stdout, stderr = proc.communicate(timeout=10)
    assert proc.returncode == -sig and b"interrupted" in stderr and not stdout, stderr
    with pytest.raises(ProcessLookupError):
        os.kill(trials, 0)
    assert (out / "stopped").exists() and not (out / "complete.json").exists()
