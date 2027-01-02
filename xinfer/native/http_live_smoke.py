"""Live HTTP/SSE smoke test against the real XSH listener.

Runs outside the sandbox gate: starts xinfer/native/http_serve_smoke.xsh on an
ephemeral loopback port, drives it with Python sockets for health, models, a
malformed head, a non-stream completion, a stream and two concurrent streams,
then waits for a clean stop.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "xinfer" / "native"))
import http_fixtures as hf  # noqa: E402

KIT = Path(os.environ.get("XINFER_NATIVE_KIT", str(ROOT / ".work" / "tmp" / "xinfer-native")))
BIN = KIT / "xsh" / "target" / "release" / "xsh"
LIB = KIT / "mlx" / "lib"
COPY = [
    "xinfer/native/http_serve_smoke.xsh",
    "xinfer/http_transport.xsh",
    "xinfer/prefix_cache.xsh",
    "xinfer/server.xsh",
    "xinfer/glimmer.xsh",
    "xinfer/tokenizer.xsh",
    "xinfer/generation.xsh",
    "xinfer/glimmer_template.xsh",
    "xinfer/glimmer_unicode.xsh",
    "xinfer/wire_json.xsh",
    "xinfer/policy/admission.xsh",
    "xinfer/policy/memory.xsh",
    "xinfer/policy/blocks.xsh",
]


def recv_all(sock: socket.socket, start: bytes) -> bytes:
    data = start
    while True:
        chunk = sock.recv(65536)
        if not chunk:
            return data
        data += chunk


def recv_response(sock: socket.socket) -> tuple[int, dict, bytes]:
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = sock.recv(65536)
        if not chunk:
            raise AssertionError(f"closed before response head: {data!r}")
        data += chunk
    head, _, rest = data.partition(b"\r\n\r\n")
    lines = head.decode("ascii").split("\r\n")
    status = int(lines[0].split(" ")[1])
    headers = {}
    for line in lines[1:]:
        name, _, value = line.partition(":")
        headers[name.lower()] = value.strip()
    if headers.get("content-type") == "text/event-stream":
        return status, headers, recv_all(sock, rest)
    size = int(headers["content-length"])
    while len(rest) < size:
        chunk = sock.recv(65536)
        if not chunk:
            raise AssertionError("closed before body")
        rest += chunk
    return status, headers, rest[:size]


def request(port: int, method: str, path: str, body: str | None = None,
            headers: dict | None = None) -> tuple[int, dict, bytes]:
    sock = socket.create_connection(("127.0.0.1", port), timeout=10)
    try:
        lines = [f"{method} {path} HTTP/1.1", "Host: 127.0.0.1", "Connection: close"]
        for key, value in (headers or {}).items():
            lines.append(f"{key}: {value}")
        payload = b""
        if body is not None:
            payload = body.encode()
            lines.append(f"Content-Length: {len(payload)}")
        sock.sendall(("\r\n".join(lines) + "\r\n\r\n").encode() + payload)
        return recv_response(sock)
    finally:
        sock.close()


def send_raw(port: int, raw: bytes) -> tuple[int, dict, bytes]:
    sock = socket.create_connection(("127.0.0.1", port), timeout=10)
    try:
        sock.sendall(raw)
        return recv_response(sock)
    finally:
        sock.close()


def parse_sse(raw: bytes) -> list[dict]:
    events = []
    rest = raw
    while len(rest) > 0:
        if not rest.startswith(b"data: "):
            raise AssertionError(f"bad SSE framing: {rest[:40]!r}")
        index = rest.find(b"\n\n")
        if index < 0:
            raise AssertionError("unterminated SSE frame")
        events.append(rest[6:index].decode())
        rest = rest[index + 2:]
    assert events[-1] == "[DONE]", events[-3:]
    return [json.loads(event) for event in events[:-1]]


def sse_summary(chunks: list[dict]) -> dict:
    out = {"role": None, "content": "", "reasoning": "", "finish": None, "usage": None, "tools": 0}
    for chunk in chunks:
        choices = chunk.get("choices", [])
        if not choices:
            continue
        choice = choices[0]
        delta = choice.get("delta", {})
        if "role" in delta:
            out["role"] = delta["role"]
        out["content"] += delta.get("content") or ""
        out["reasoning"] += delta.get("reasoning_content") or ""
        out["tools"] += len(delta.get("tool_calls") or [])
        if choice.get("finish_reason") is not None:
            out["finish"] = choice["finish_reason"]
        if chunk.get("usage") is not None:
            out["usage"] = chunk["usage"]
    return out


def main() -> int:
    started = time.monotonic()
    tmp = Path(os.environ.get("TMPDIR", str(ROOT / ".work" / "tmp")))
    tmp.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="http-live.", dir=tmp))
    assert run.name.startswith("http-live.") and run.resolve() != Path.cwd().resolve()
    for rel in COPY:
        shutil.copy(ROOT / rel, run / Path(rel).name)
    hf.prepare(run)
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(run),
        "TMPDIR": str(run),
        "XSH_PREPARED_CACHE": "off",
        "DYLD_LIBRARY_PATH": str(LIB),
    }
    proc = subprocess.Popen([str(BIN), "http_serve_smoke.xsh"], cwd=run, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    out = err = ""
    status = 1
    try:
        port_file = run / "port"
        deadline = time.monotonic() + 30
        while not port_file.exists():
            if proc.poll() is not None:
                raise AssertionError(f"server exited early rc={proc.returncode}")
            if time.monotonic() > deadline:
                raise AssertionError("port file timeout")
            time.sleep(0.02)
        port = int(port_file.read_text().strip())
        started_server = time.monotonic() - started
        print(f"listening on 127.0.0.1:{port} after {started_server:.2f}s")

        code, headers, body = request(port, "GET", "/v1/health")
        assert code == 200 and json.loads(body) == {"status": "ok"}, (code, body)
        assert headers["content-type"] == "application/json"

        code, _, body = request(port, "GET", "/v1/models")
        doc = json.loads(body)
        assert code == 200 and doc["data"][0]["id"] == "fx", doc

        code, _, body = send_raw(port, b"GET /health HTTP/1.1\r\nBad : x\r\n\r\n")
        assert code == 400 and json.loads(body)["error"]["message"] == "malformed-head", body

        doc_body = hf.bodies()["doc"]
        code, headers, body = request(port, "POST", "/v1/chat/completions", doc_body,
                                      {"Content-Type": "application/json"})
        doc = json.loads(body)
        assert code == 200 and headers["content-type"] == "application/json", (code, headers)
        message = doc["choices"][0]["message"]
        assert message["role"] == "assistant" and message["content"] == "hello", message
        usage = doc["usage"]
        assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"], usage
        assert doc["choices"][0]["finish_reason"] == "stop"

        stream_body = hf.bodies()["stream-a"]
        code, headers, raw = request(port, "POST", "/v1/chat/completions", stream_body,
                                     {"Content-Type": "application/json",
                                      "Accept": "text/event-stream"})
        assert code == 200 and headers["content-type"] == "text/event-stream", (code, headers)
        summary = sse_summary(parse_sse(raw))
        assert summary["role"] == "assistant" and summary["content"] == "one", summary
        assert summary["finish"] == "stop", summary
        assert summary["usage"]["total_tokens"] == summary["usage"]["prompt_tokens"] + summary["usage"]["completion_tokens"]

        start_gate = threading.Event()
        results: list[dict | None] = [None, None]
        errors: list[BaseException | None] = [None, None]

        def worker(index: int) -> None:
            try:
                start_gate.wait(timeout=10)
                code, headers, raw = request(
                    port, "POST", "/v1/chat/completions", stream_body,
                    {"Content-Type": "application/json", "Accept": "text/event-stream"})
                assert code == 200 and headers["content-type"] == "text/event-stream"
                results[index] = sse_summary(parse_sse(raw))
            except BaseException as exc:  # noqa: BLE001
                errors[index] = exc

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(2)]
        for thread in threads:
            thread.start()
        start_gate.set()
        for thread in threads:
            thread.join(timeout=30)
        for index in range(2):
            if errors[index] is not None:
                raise AssertionError(f"concurrent stream {index} failed: {errors[index]!r}")
            summary = results[index]
            assert summary is not None and summary["content"] == "one" and summary["finish"] == "stop", summary

        out, err = proc.communicate(timeout=30)
        assert proc.returncode == 0, f"server rc={proc.returncode}"
        assert "DONE chats=4" in out, out
        elapsed = time.monotonic() - started
        print(f"live smoke passed: {out.strip()} in {elapsed:.2f}s")
        status = 0
    except BaseException:
        traceback.print_exc()
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
        if not out:
            try:
                out, err = proc.communicate(timeout=5)
            except Exception:
                pass
        if status != 0:
            print(f"server stdout: {out!r}\nserver stderr: {err!r}")
        shutil.rmtree(run, ignore_errors=True)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
