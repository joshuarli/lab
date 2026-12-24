import contextlib
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import threading

import pytest

import guest_inference as inference
import neutrino

REPLY = {"model": "neutrino-2", "choices": [{"finish_reason": "stop", "message": {
    "role": "assistant", "content": "print 42", "reasoning_content": "easy"}}],
    "usage": {"prompt_tokens": 9, "completion_tokens": 5, "prompt_tokens_details": {"cached_tokens": 4}}}


@pytest.fixture
def home(tmp_path, monkeypatch):
    (tmp_path / "run").mkdir()
    (tmp_path / "api-key").write_text("secret")
    monkeypatch.setattr(neutrino, "HOME", tmp_path)
    return tmp_path


@contextlib.contextmanager
def server(*, version=neutrino.PINS["runtime"]["version"], model=neutrino.MODEL, key="secret"):
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def answer(self, code, data):
            body = json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                self.answer(200, dict(version=version, auth_required=key is not None))
            elif key is not None and self.headers["Authorization"] != f"Bearer {key}":
                self.answer(401, {})
            else:
                self.answer(200, dict(data=[dict(id=model)]))

        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.answer(200, REPLY)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as http:
        threading.Thread(target=http.serve_forever, daemon=True).start()
        yield http.server_address[1], seen
        http.shutdown()


def test_identity_needs_the_pinned_runtime_model_and_key(home):
    with server() as (port, _):
        assert neutrino.check_identity(port)["auth_required"]
    for wrong in (dict(version="0.0.1"), dict(model="other"), dict(key=None)):
        with server(**wrong) as (port, _), pytest.raises(neutrino.Failure):
            neutrino.check_identity(port)


def test_a_foreign_listener_is_neither_reused_nor_stopped(home):
    with server() as (port, _):
        with pytest.raises(neutrino.Failure, match="another process"):
            neutrino.serve(port)
        (home / f"run/{port}.pid").write_text(str(next(iter(neutrino.listeners(port)))))
        with pytest.raises(neutrino.Failure, match="not this Neutrino-2 server"):
            neutrino.stop(port)
        assert neutrino.check_identity(port)


def test_a_download_with_another_digest_is_never_installed(tmp_path):
    source = tmp_path / "source"
    source.write_bytes(b"changed")
    target = tmp_path / "weights"
    with pytest.raises(neutrino.Failure, match="SHA-256"):
        neutrino.fetch(source.as_uri(), target, hashlib.sha256(b"pinned").hexdigest())
    assert not target.exists()


def test_the_author_answers_in_the_harness_record_format(home, tmp_path):
    prompt = tmp_path / "prompt.md"
    prompt.write_text("Print 42.")
    author = Path(neutrino.__file__).with_name("neutrino_author.py")
    with server() as (port, seen):
        command = [sys.executable, author, "exec", "--json", "--preset", "empty", "--max-model-steps", "1", "--model", "neutrino-2",
                   "--reasoning-effort", "medium", "--workspace", tmp_path, "-c", 'run.system_prompt="Reply with the program."',
                   "--prompt-file", prompt]
        env = dict(NEUTRINO_HOME=str(home), NEUTRINO_PORT=str(port), NEUTRINO_EFFORT="low", PATH="/usr/bin:/bin")
        ran = subprocess.run(command, env=env, text=True, stdout=subprocess.PIPE, check=True)
    [body] = seen
    assert body["reasoning_effort"] == "low"
    assert body["messages"] == [dict(role="system", content="Reply with the program."), dict(role="user", content="Print 42.")]
    status, usage, terminal = map(json.loads, ran.stdout.splitlines())
    assert status["payload"]["event"]["details"]["facets"][0]["detail"]["model"] == "neutrino-2"
    assert usage["payload"]["models"][0]["input_tokens"] == 9
    assert usage["payload"]["reasoning_chars"] == 4
    assert terminal["payload"]["text"] == "print 42"


def test_guest_requests_carry_neutrino_settings_and_no_glimmer_template():
    route = inference.settings(inference.NEUTRINO)["providers"]["omlx"]["model_metadata"]["neutrino-2"]
    assert route["reasoning_efforts"] == {"low": {"reasoning_effort": "low"}}
    assert "chat_template_kwargs" not in json.dumps(route)
    glimmer = inference.settings(inference.INT4)["providers"]["omlx"]["model_metadata"][inference.INT4.name]
    assert glimmer["request"] == inference.SAMPLING
    assert glimmer["reasoning_efforts"] == {"low": {"chat_template_kwargs": inference.SAMPLING["chat_template_kwargs"]}}
