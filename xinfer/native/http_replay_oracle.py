"""XINF-6 oracle: independent HTTP/1.1 + SSE transport framing and hub model.

Tooling only: never executed by the candidate. The oracle builds expected raw
response bytes and expected per-step traces independently of the XSH module,
using the independent Python server of stage4_oracle for fake-logits chat
transcripts.
"""

from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "xinfer" / "reference"))
sys.path.insert(0, str(ROOT / "xinfer" / "native"))
import stage4_oracle as s4  # noqa: E402
import http_fixtures as hf  # noqa: E402

MODEL = s4.MODEL
MAX_HEAD = 65536
MAX_BODY = 8388608
SSE_HEAD = (b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n"
            b"Cache-Control: no-cache\r\nConnection: close\r\n\r\n")
HEALTH_DOC = json.dumps({"status": "ok"}, separators=(",", ":"), sort_keys=True)
MODELS_DOC = json.dumps(
    {"object": "list", "data": [{"id": MODEL, "object": "model", "created": 0,
                                 "owned_by": "xinfer"}]},
    separators=(",", ":"), sort_keys=True)


def reason_phrase(status: int) -> str:
    return {
        200: "OK", 400: "Bad Request", 404: "Not Found", 405: "Method Not Allowed",
        411: "Length Required", 413: "Payload Too Large",
        431: "Request Header Fields Too Large", 500: "Internal Server Error",
    }.get(status, "Error")


def json_response(status: int, body: str, keep: bool) -> bytes:
    payload = body.encode()
    conn = "keep-alive" if keep else "close"
    head = (f"HTTP/1.1 {status} {reason_phrase(status)}\r\nContent-Type: application/json\r\n"
            f"Content-Length: {len(payload)}\r\nConnection: {conn}\r\n\r\n")
    return head.encode() + payload


def error_response(status: int, code: str, keep: bool) -> bytes:
    return json_response(status, s4.error_document(code), keep)


class MalformedHead(Exception):
    pass


class HeadTooLarge(Exception):
    pass


def parse_head(data: bytes):
    if len(data) > MAX_HEAD:
        raise HeadTooLarge()
    end = data.find(b"\r\n\r\n")
    if end < 0:
        return None
    consumed = end + 4
    if consumed > MAX_HEAD:
        raise HeadTooLarge()
    try:
        text = data[:end].decode("ascii")
    except UnicodeDecodeError as exc:
        raise MalformedHead() from exc
    lines = text.split("\r\n")
    parts = lines[0].split(" ")
    if len(parts) != 3:
        raise MalformedHead()
    method, target, version = parts
    if not method or not target or version not in ("HTTP/1.1", "HTTP/1.0"):
        raise MalformedHead()
    headers = []
    for line in lines[1:]:
        name, sep, value = line.partition(":")
        if not sep or not name or " " in name or "\t" in name:
            raise MalformedHead()
        headers.append({"name": name, "value": value.strip(" \t")})
    if len(headers) > 128:
        raise HeadTooLarge()
    return {"consumed": consumed, "headers": headers, "method": method,
            "target": target, "version": version}


def header_value(headers: list[dict], want: str) -> str | None:
    for header in headers:
        if header["name"].lower() == want:
            return header["value"]
    return None


def request_keep_alive(version: str, connection: str) -> bool:
    lowered = connection.strip().lower()
    if lowered == "close":
        return False
    if version == "HTTP/1.1":
        return True
    return lowered == "keep-alive"


class PyConn:
    def __init__(self, id: str) -> None:
        self.id = id
        self.inbuf = b""
        self.outbuf = b""
        self.active: str | None = None
        self.stream = False
        self.keep_alive = True
        self.closed = False
        self.peer_closed = False
        self.reported = False


class Hub:
    def __init__(self, srv) -> None:
        self.srv = srv
        self.conns: list[PyConn] = []
        self.next_id = 0

    def feed(self, id: str, data: bytes) -> None:
        for c in self.conns:
            if c.id == id:
                c.inbuf += data
                return
        c = PyConn(id)
        c.inbuf = data
        self.conns.append(c)

    def disconnect(self, id: str) -> None:
        for c in self.conns:
            if c.id == id:
                c.peer_closed = True
                if c.active is not None:
                    self.srv.cancel(c.active)
                    c.active = None
                    c.closed = True
                elif len(c.inbuf) == 0:
                    c.closed = True

    def done(self) -> bool:
        return bool(self.conns) and all(c.closed for c in self.conns)

    def reject_close(self, c: PyConn, status: int, code: str) -> None:
        c.outbuf += error_response(status, code, False)
        c.inbuf = b""
        c.closed = True

    def reject_after(self, c: PyConn, rest: bytes, status: int, code: str,
                     keep: bool) -> None:
        connection_keep = keep and not c.peer_closed
        c.outbuf += error_response(status, code, connection_keep)
        c.inbuf = rest
        if not connection_keep:
            c.closed = True

    def handle_head(self, c: PyConn, head: dict) -> bool:
        path = head["target"].split("?", 1)[0]
        conn_hdr = header_value(head["headers"], "connection") or ""
        keep = request_keep_alive(head["version"], conn_hdr)
        rest = c.inbuf[head["consumed"]:]
        if path in ("/health", "/v1/health"):
            if head["method"] != "GET":
                self.reject_close(c, 405, "method-not-allowed")
                return True
            connection_keep = keep and not c.peer_closed
            c.inbuf = rest
            c.outbuf += json_response(200, HEALTH_DOC, connection_keep)
            if not connection_keep:
                c.closed = True
            return True
        if path == "/v1/models":
            if head["method"] != "GET":
                self.reject_close(c, 405, "method-not-allowed")
                return True
            connection_keep = keep and not c.peer_closed
            c.inbuf = rest
            c.outbuf += json_response(200, MODELS_DOC, connection_keep)
            if not connection_keep:
                c.closed = True
            return True
        if path == "/v1/chat/completions":
            if head["method"] != "POST":
                self.reject_close(c, 405, "method-not-allowed")
                return True
            enc = header_value(head["headers"], "transfer-encoding")
            if enc is not None and enc.strip().lower() != "identity":
                self.reject_close(c, 400, "transfer-encoding")
                return True
            raw_len = header_value(head["headers"], "content-length")
            if raw_len is None:
                self.reject_close(c, 411, "length-required")
                return True
            try:
                length = int(raw_len.strip(), 10)
            except ValueError:
                self.reject_close(c, 400, "content-length")
                return True
            if length < 0:
                self.reject_close(c, 400, "content-length")
                return True
            if length > MAX_BODY:
                self.reject_close(c, 413, "body-too-large")
                return True
            if len(rest) < length:
                return False
            body = rest[:length]
            after = rest[length:]
            try:
                text = body.decode("utf-8")
            except UnicodeDecodeError:
                self.reject_after(c, after, 400, "request-json", keep)
                return True
            status, value = s4.parse_chat_request(text)
            if status == "error":
                self.reject_after(c, after, 400, value, keep)
                return True
            if value["model"] != self.srv.model:
                self.reject_after(c, after, 404, "request-model", keep)
                return True
            id = f"r{self.next_id}"
            code = self.srv.submit(id, text)
            if code is not None:
                self.reject_after(c, after, 400, code, keep)
                return True
            self.next_id += 1
            c.inbuf = after
            if value["stream"]:
                c.outbuf += SSE_HEAD
                c.active = id
                c.stream = True
                c.keep_alive = False
            else:
                c.active = id
                c.stream = False
                c.keep_alive = keep
            return True
        self.reject_close(c, 404, "not-found")
        return True

    def pump(self, c: PyConn) -> None:
        progress = True
        while progress and not c.closed and c.active is None and len(c.inbuf) > 0:
            progress = False
            try:
                head = parse_head(c.inbuf)
            except HeadTooLarge:
                self.reject_close(c, 431, "head-too-large")
                return
            except MalformedHead:
                self.reject_close(c, 400, "malformed-head")
                return
            if head is None:
                if len(c.inbuf) > MAX_HEAD:
                    self.reject_close(c, 431, "head-too-large")
                return
            progress = self.handle_head(c, head)

    def deliver(self, event: dict) -> None:
        for c in self.conns:
            if c.active is not None and c.active == event["id"]:
                if c.stream:
                    c.outbuf += event["frame"].encode()
                    if event["frame"] == "data: [DONE]\n\n":
                        c.active = None
                        c.closed = True
                elif event["final"]:
                    status = 500 if "server_error" in event["frame"] else 200
                    connection_keep = c.keep_alive and not c.peer_closed
                    c.outbuf += json_response(status, event["frame"], connection_keep)
                    c.active = None
                    if not connection_keep:
                        c.closed = True

    def step(self) -> list[dict]:
        for c in self.conns:
            if not c.closed and c.active is None:
                self.pump(c)
        self.srv.tick(False, False)
        for event in self.srv.take():
            self.deliver(event)
        for c in self.conns:
            if not c.closed and c.active is None and len(c.inbuf) > 0:
                self.pump(c)
        emits = []
        for c in self.conns:
            if len(c.outbuf) > 0 or (c.closed and not c.reported):
                emits.append({"id": c.id, "hex": c.outbuf.hex(), "closed": c.closed})
                c.outbuf = b""
                if c.closed:
                    c.reported = True
        return emits


def trace_new() -> dict:
    return {"steps": [], "conns": {}, "closed": {}}


def trace_add(trace: dict, emits: list[dict]) -> dict:
    row = []
    conns = dict(trace["conns"])
    closed = dict(trace["closed"])
    for emit in emits:
        row.append({"id": emit["id"], "hex": emit["hex"], "closed": emit["closed"]})
        conns[emit["id"]] = conns.get(emit["id"], "") + emit["hex"]
        closed[emit["id"]] = emit["closed"]
    return {"steps": trace["steps"] + [row], "conns": conns, "closed": closed}


class Drive:
    def __init__(self, hub: Hub) -> None:
        self.hub = hub
        self.trace = trace_new()

    def feed(self, id: str, data: str) -> "Drive":
        self.hub.feed(id, data.encode())
        return self

    def advance(self) -> "Drive":
        self.trace = trace_add(self.trace, self.hub.step())
        return self

    def drive_fixed(self, count: int) -> "Drive":
        for _ in range(count):
            self.advance()
        return self

    def drive_done(self, limit: int) -> "Drive":
        i = 0
        while not self.hub.done() and i < limit:
            self.advance()
            i += 1
        return self

    def drive_emit(self, limit: int) -> "Drive":
        seen = False
        i = 0
        while not seen and i < limit:
            self.advance()
            if self.trace["steps"] and self.trace["steps"][-1]:
                seen = True
            i += 1
        return self

    def view(self, name: str) -> dict:
        return {
            "name": name,
            "steps": self.trace["steps"],
            "conns": self.trace["conns"],
            "closed": self.trace["closed"],
            "completed": self.hub.srv.completed,
            "aborted": self.hub.srv.aborted,
            "failed": self.hub.srv.failed,
        }


def chat_request(body: str, connection: str) -> str:
    size = len(body.encode())
    return ("POST /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1\r\n"
            "Content-Type: application/json\r\n"
            f"Content-Length: {size}\r\nConnection: {connection}\r\n\r\n" + body)


def health_request(connection: str) -> str:
    return f"GET /health HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: {connection}\r\n\r\n"


# --------------------------------------------------------------------------
# Semantic response inspection


def parse_json_responses(raw: bytes) -> list[dict]:
    out = []
    rest = raw
    while len(rest) > 0:
        end = rest.find(b"\r\n\r\n")
        if end < 0:
            raise AssertionError(f"incomplete response head: {rest[:80]!r}")
        head = rest[:end].decode("ascii")
        lines = head.split("\r\n")
        parts = lines[0].split(" ")
        assert parts[0] == "HTTP/1.1", lines[0]
        status = int(parts[1])
        headers = {}
        for line in lines[1:]:
            name, sep, value = line.partition(":")
            assert sep, line
            headers[name.lower()] = value.strip()
        assert headers.get("content-type") == "application/json", headers
        assert "content-length" in headers, headers
        size = int(headers["content-length"])
        body = rest[end + 4:end + 4 + size]
        assert len(body) == size, "truncated response body"
        rest = rest[end + 4 + size:]
        out.append({"status": status, "headers": headers, "body": body.decode(),
                    "json": json.loads(body.decode())})
    return out


def parse_sse(raw: bytes) -> tuple[dict, list[str], list[dict]]:
    assert raw.startswith(SSE_HEAD), raw[:120]
    rest = raw[len(SSE_HEAD):]
    events = []
    while len(rest) > 0:
        assert rest.startswith(b"data: "), rest[:40]
        index = rest.find(b"\n\n")
        assert index >= 0, "unterminated SSE frame"
        events.append(rest[6:index].decode())
        rest = rest[index + 2:]
    assert events and events[-1] == "[DONE]", events[-3:]
    chunks = [json.loads(event) for event in events[:-1]]
    return {"status": 200}, events, chunks


def fx_grammar(chunks: list[dict]) -> None:
    ids = set()
    models = set()
    finished = False
    for chunk in chunks:
        assert "choices" in chunk, chunk
        choices = chunk["choices"]
        assert isinstance(choices, list) and len(choices) <= 1, chunk
        if "usage" in chunk and chunk["usage"] is not None:
            usage = chunk["usage"]
            for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                assert isinstance(usage.get(key), int), usage
            assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"], usage
        if "id" in chunk:
            assert isinstance(chunk["id"], str) and 0 < len(chunk["id"]) <= 256, chunk["id"]
            ids.add(chunk["id"])
        if "model" in chunk:
            assert isinstance(chunk["model"], str) and len(chunk["model"]) <= 1024, chunk["model"]
            models.add(chunk["model"])
        assert "error" not in chunk, chunk
        if finished:
            assert choices == [], chunk
            continue
        assert len(choices) == 1, chunk
        choice = choices[0]
        assert choice.get("index") == 0, choice
        delta = choice.get("delta")
        assert isinstance(delta, dict), choice
        if "role" in delta:
            assert delta["role"] == "assistant", delta
        for key in ("content", "reasoning_content", "reasoning"):
            if key in delta and delta[key] is not None:
                assert isinstance(delta[key], str), delta
        if "tool_calls" in delta and delta["tool_calls"] is not None:
            assert isinstance(delta["tool_calls"], list), delta
            for item in delta["tool_calls"]:
                assert isinstance(item.get("index"), int), item
                assert isinstance(item.get("id"), str) and item["id"], item
                assert item.get("type") == "function", item
                fn = item.get("function")
                assert isinstance(fn, dict), item
                assert isinstance(fn.get("name"), str), fn
                assert isinstance(fn.get("arguments"), str), fn
        reason = choice.get("finish_reason")
        assert reason in (None, "stop", "tool_calls", "length", "content_filter"), choice
        if reason is not None:
            finished = True
    assert finished, "stream ended without finish_reason"
    assert len(ids) <= 1, ids
    assert len(models) <= 1, models


def sse_deltas(chunks: list[dict]) -> dict:
    out = {"role": None, "content": "", "reasoning": "", "tools": [], "finish": None, "usage": None}
    for chunk in chunks:
        choices = chunk.get("choices", [])
        if not choices:
            continue
        choice = choices[0]
        delta = choice.get("delta", {})
        if "role" in delta:
            out["role"] = delta["role"]
        if "content" in delta and delta["content"]:
            out["content"] += delta["content"]
        if "reasoning_content" in delta and delta["reasoning_content"]:
            out["reasoning"] += delta["reasoning_content"]
        if "tool_calls" in delta and delta["tool_calls"]:
            out["tools"].extend(delta["tool_calls"])
        if choice.get("finish_reason") is not None:
            out["finish"] = choice["finish_reason"]
        if "usage" in chunk and chunk["usage"] is not None:
            out["usage"] = chunk["usage"]
    return out


# --------------------------------------------------------------------------
# Expected scenarios


class Fixture:
    def __init__(self, directory: Path) -> None:
        self.dir = directory
        raw = json.loads((directory / "http_fixtures.json").read_text())
        self.bodies = raw["bodies"]
        self.scripts = raw["scripts"]
        self.chunk = raw["chunk"]
        self.slots = raw["slots"]
        self.tok = s4.full_tok()

    def hub(self, pairs: list[tuple[str, str]]) -> Hub:
        fake = {key: self.scripts[name] for key, name in pairs}
        srv = s4.PyServer(self.tok, "fake", "cpu", s4.MINI_S, self.chunk, self.slots,
                          fake_logits=fake)
        return Hub(srv)


def expected_scenarios(fx: Fixture) -> dict[str, dict]:
    views = {}

    d = Drive(fx.hub([]))
    d.feed("c0", "GET /v1/models HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n").advance()
    d.feed("c0", health_request("keep-alive")).advance()
    d.feed("c0", "GET /v1/health HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n").advance()
    views["models_health"] = d.view("models_health")

    d = Drive(fx.hub([]))
    d.feed("c0", "GET /v1/health HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n").drive_fixed(1)
    views["health_http10"] = d.view("health_http10")

    d = Drive(fx.hub([]))
    d.feed("c0", "GET /nope HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n").drive_fixed(1)
    views["not_found"] = d.view("not_found")

    d = Drive(fx.hub([]))
    d.feed("c0", "POST /v1/models HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: 0\r\n\r\n").drive_fixed(1)
    views["method_models"] = d.view("method_models")

    d = Drive(fx.hub([]))
    d.feed("c0", "GET /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n").drive_fixed(1)
    views["method_chat"] = d.view("method_chat")

    d = Drive(fx.hub([]))
    d.feed("c0", chat_request("{not json", "close")).drive_fixed(1)
    views["bad_json"] = d.view("bad_json")

    d = Drive(fx.hub([]))
    d.feed("c0", chat_request('{"model":"fx"}', "keep-alive")).advance()
    d.feed("c0", health_request("close")).advance()
    views["bad_schema_keepalive"] = d.view("bad_schema_keepalive")

    d = Drive(fx.hub([]))
    d.feed("c0", chat_request("", "close")).drive_fixed(1)
    views["empty_body"] = d.view("empty_body")

    d = Drive(fx.hub([]))
    d.feed("c0", "GET /health HTTP/1.1\r\nBad : x\r\n\r\n").drive_fixed(1)
    views["malformed_head"] = d.view("malformed_head")

    d = Drive(fx.hub([]))
    d.feed("c0", "GET /health HTTP/1.1\r\nX-Pad: " + "a" * 70000 + "\r\n\r\n").drive_fixed(1)
    views["head_too_large"] = d.view("head_too_large")

    d = Drive(fx.hub([]))
    d.feed("c0", "POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\n\r\n{}").drive_fixed(1)
    views["missing_length"] = d.view("missing_length")

    d = Drive(fx.hub([]))
    d.feed("c0", "POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\n"
                 "Transfer-Encoding: chunked\r\n\r\n{}").drive_fixed(1)
    views["chunked_encoding"] = d.view("chunked_encoding")

    d = Drive(fx.hub([]))
    d.feed("c0", "POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\n"
                 "Content-Length: abc\r\n\r\n{}").drive_fixed(1)
    views["bad_length"] = d.view("bad_length")

    d = Drive(fx.hub([]))
    d.feed("c0", "POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\n"
                 "Content-Length: 8388609\r\n\r\n").drive_fixed(1)
    views["body_too_large"] = d.view("body_too_large")

    d = Drive(fx.hub([]))
    d.feed("c0", chat_request(fx.bodies["wrong-model"], "keep-alive")).advance()
    d.feed("c0", health_request("close")).advance()
    views["unknown_model_keepalive"] = d.view("unknown_model_keepalive")

    d = Drive(fx.hub([("r0", "stream-tools")]))
    d.feed("c0", chat_request(fx.bodies["stream-tools"], "close")).drive_done(200)
    views["stream_tools"] = d.view("stream_tools")

    d = Drive(fx.hub([("r0", "doc-tools")]))
    d.feed("c0", chat_request(fx.bodies["doc-tools"], "keep-alive")).drive_emit(200)
    d.feed("c0", health_request("close")).advance()
    views["doc_tools_keepalive"] = d.view("doc_tools_keepalive")

    d = Drive(fx.hub([("r0", "doc-reasoning")]))
    d.feed("c0", chat_request(fx.bodies["doc-reasoning"], "close")).drive_done(200)
    views["doc_reasoning"] = d.view("doc_reasoning")

    d = Drive(fx.hub([("r0", "fx")]))
    d.feed("c0", chat_request(fx.bodies["fx-exact"], "close")).drive_done(200)
    views["fx_exact"] = d.view("fx_exact")

    d = Drive(fx.hub([]))
    d.feed("c0", chat_request(fx.bodies["fx-tools-nested"], "close")).drive_fixed(1)
    views["fx_tools_nested"] = d.view("fx_tools_nested")

    d = Drive(fx.hub([("r0", "stream-tools")]))
    d.feed("c0", chat_request(fx.bodies["fx-accepted"], "close")).drive_done(200)
    views["fx_accepted"] = d.view("fx_accepted")

    d = Drive(fx.hub([("r0", "stream-a"), ("r1", "stream-b")]))
    d.feed("c0", chat_request(fx.bodies["stream-a"], "close"))
    d.feed("c1", chat_request(fx.bodies["stream-b"], "close")).drive_done(200)
    views["concurrent_streams"] = d.view("concurrent_streams")

    d = Drive(fx.hub([("r0", "stream-a")]))
    full = chat_request(fx.bodies["stream-a"], "close")
    head_end = full.find("\r\n\r\n") + 4
    body_end = len(full.encode())
    middle = head_end + (body_end - head_end) // 2
    data = full.encode()
    d.feed("c0", data[0:5].decode()).advance()
    d.feed("c0", data[5:25].decode()).advance()
    d.feed("c0", data[25:middle].decode()).advance()
    d.feed("c0", data[middle:body_end].decode()).advance()
    d.drive_done(200)
    views["partial_bytes"] = d.view("partial_bytes")

    return views


# --------------------------------------------------------------------------
# Semantic checks


def check_semantics(views: dict[str, dict]) -> None:
    def conn_bytes(name: str, id: str) -> bytes:
        raw = views[name]["conns"].get(id, "")
        return bytes.fromhex(raw)

    responses = parse_json_responses(conn_bytes("models_health", "c0"))
    assert len(responses) == 3, len(responses)
    assert responses[0]["status"] == 200 and responses[0]["json"] == json.loads(MODELS_DOC)
    assert responses[0]["json"]["data"][0]["id"] == MODEL
    assert responses[0]["headers"]["connection"] == "keep-alive"
    assert responses[1]["status"] == 200 and responses[1]["json"] == {"status": "ok"}
    assert responses[1]["headers"]["connection"] == "keep-alive"
    assert responses[2]["status"] == 200 and responses[2]["headers"]["connection"] == "close"
    assert views["models_health"]["steps"][0][0]["closed"] is False
    assert views["models_health"]["steps"][1][0]["closed"] is False
    assert views["models_health"]["steps"][2][0]["closed"] is True
    assert views["models_health"]["closed"]["c0"] is True

    r = parse_json_responses(conn_bytes("health_http10", "c0"))
    assert len(r) == 1 and r[0]["status"] == 200 and r[0]["json"] == {"status": "ok"}
    assert r[0]["headers"]["connection"] == "close"
    assert views["health_http10"]["closed"]["c0"] is True

    r = parse_json_responses(conn_bytes("not_found", "c0"))
    assert len(r) == 1 and r[0]["status"] == 404
    assert r[0]["json"] == {"error": {"message": "not-found", "type": "invalid_request_error"}}
    assert views["not_found"]["closed"]["c0"] is True

    for name in ("method_models", "method_chat"):
        r = parse_json_responses(conn_bytes(name, "c0"))
        assert len(r) == 1 and r[0]["status"] == 405, (name, r)
        assert r[0]["json"]["error"]["type"] == "invalid_request_error"
        assert views[name]["closed"]["c0"] is True

    r = parse_json_responses(conn_bytes("bad_json", "c0"))
    assert r[0]["status"] == 400 and r[0]["json"]["error"] == {
        "message": "request-json", "type": "invalid_request_error"}
    r = parse_json_responses(conn_bytes("empty_body", "c0"))
    assert r[0]["status"] == 400 and r[0]["json"]["error"]["message"] == "request-json"
    r = parse_json_responses(conn_bytes("bad_schema_keepalive", "c0"))
    assert len(r) == 2
    assert r[0]["status"] == 400 and r[0]["json"]["error"]["message"] == "request-schema"
    assert r[0]["headers"]["connection"] == "keep-alive"
    assert r[1]["status"] == 200 and r[1]["json"] == {"status": "ok"}
    assert views["bad_schema_keepalive"]["steps"][0][0]["closed"] is False
    assert views["bad_schema_keepalive"]["closed"]["c0"] is True
    r = parse_json_responses(conn_bytes("malformed_head", "c0"))
    assert r[0]["status"] == 400 and r[0]["json"]["error"]["message"] == "malformed-head"
    r = parse_json_responses(conn_bytes("head_too_large", "c0"))
    assert r[0]["status"] == 431 and r[0]["json"]["error"]["message"] == "head-too-large"
    r = parse_json_responses(conn_bytes("missing_length", "c0"))
    assert r[0]["status"] == 411 and r[0]["json"]["error"]["message"] == "length-required"
    r = parse_json_responses(conn_bytes("chunked_encoding", "c0"))
    assert r[0]["status"] == 400 and r[0]["json"]["error"]["message"] == "transfer-encoding"
    r = parse_json_responses(conn_bytes("bad_length", "c0"))
    assert r[0]["status"] == 400 and r[0]["json"]["error"]["message"] == "content-length"
    r = parse_json_responses(conn_bytes("body_too_large", "c0"))
    assert r[0]["status"] == 413 and r[0]["json"]["error"]["message"] == "body-too-large"

    r = parse_json_responses(conn_bytes("unknown_model_keepalive", "c0"))
    assert len(r) == 2 and r[0]["status"] == 404
    assert r[0]["json"]["error"]["message"] == "request-model"
    assert r[0]["headers"]["connection"] == "keep-alive"
    assert r[1]["status"] == 200
    assert views["unknown_model_keepalive"]["closed"]["c0"] is True

    _, events, chunks = parse_sse(conn_bytes("stream_tools", "c0"))
    deltas = sse_deltas(chunks)
    assert deltas["role"] == "assistant"
    assert deltas["reasoning"] == "think"
    assert deltas["content"] == "hi"
    assert len(deltas["tools"]) == 1
    tool = deltas["tools"][0]
    assert tool["index"] == 0 and tool["type"] == "function"
    assert tool["function"]["name"] == "bash"
    assert json.loads(tool["function"]["arguments"]) == {"command": "ls"}
    assert deltas["finish"] == "tool_calls"
    assert deltas["usage"]["total_tokens"] == deltas["usage"]["prompt_tokens"] + deltas["usage"]["completion_tokens"]
    assert events[-1] == "[DONE]"
    assert events[0].startswith('{"choices":[{"delta":{"role":"assistant"')
    assert views["stream_tools"]["closed"]["c0"] is True
    assert views["stream_tools"]["steps"][0][0]["closed"] is False
    assert views["stream_tools"]["steps"][-1][0]["closed"] is True

    r = parse_json_responses(conn_bytes("doc_tools_keepalive", "c0"))
    assert len(r) == 2, len(r)
    doc = r[0]["json"]
    assert r[0]["status"] == 200 and r[0]["headers"]["connection"] == "keep-alive"
    assert doc["object"] == "chat.completion" and doc["model"] == MODEL
    assert doc["id"] == "chatcmpl-r0"
    message = doc["choices"][0]["message"]
    assert message["role"] == "assistant"
    assert message["content"] == "done"
    assert message["reasoning_content"] == "why"
    assert message["tool_calls"][0]["function"] == {"name": "bash", "arguments": '{"command":"ls"}'}
    assert doc["choices"][0]["finish_reason"] == "tool_calls"
    usage = doc["usage"]
    assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"]
    assert r[1]["status"] == 200 and r[1]["json"] == {"status": "ok"}
    assert r[1]["headers"]["connection"] == "close"
    assert views["doc_tools_keepalive"]["steps"][-1][0]["closed"] is True
    assert views["doc_tools_keepalive"]["completed"] == 1

    r = parse_json_responses(conn_bytes("doc_reasoning", "c0"))
    doc = r[0]["json"]
    assert doc["choices"][0]["message"]["content"] == "done"
    assert doc["choices"][0]["message"]["reasoning_content"] == "why"
    assert doc["choices"][0]["message"].get("tool_calls") is None
    assert doc["choices"][0]["finish_reason"] == "stop"
    assert r[0]["headers"]["connection"] == "close"
    assert views["doc_reasoning"]["closed"]["c0"] is True

    _, events, chunks = parse_sse(conn_bytes("fx_exact", "c0"))
    fx_grammar(chunks)
    deltas = sse_deltas(chunks)
    assert deltas["reasoning"] == "plan" and deltas["content"] == "answer"
    assert deltas["finish"] == "stop"
    assert events[-1] == "[DONE]"

    r = parse_json_responses(conn_bytes("fx_tools_nested", "c0"))
    assert r[0]["status"] == 400 and r[0]["json"]["error"]["message"] == "request-schema"

    _, events, chunks = parse_sse(conn_bytes("fx_accepted", "c0"))
    fx_grammar(chunks)
    deltas = sse_deltas(chunks)
    assert deltas["reasoning"] == "think" and deltas["content"] == "hi"
    assert deltas["tools"][0]["function"]["name"] == "bash"
    assert deltas["finish"] == "tool_calls"

    _, _, chunks_a = parse_sse(conn_bytes("concurrent_streams", "c0"))
    _, _, chunks_b = parse_sse(conn_bytes("concurrent_streams", "c1"))
    assert sse_deltas(chunks_a)["content"] == "one"
    assert sse_deltas(chunks_b)["content"] == "two"
    assert sse_deltas(chunks_a)["finish"] == "stop"
    assert sse_deltas(chunks_b)["finish"] == "stop"
    both = [step for step in views["concurrent_streams"]["steps"]
            if {row["id"] for row in step} == {"c0", "c1"}]
    assert len(both) >= 2, both
    for step in both:
        assert [row["id"] for row in step] == ["c0", "c1"], step
    assert views["concurrent_streams"]["completed"] == 2
    assert views["concurrent_streams"]["closed"] == {"c0": True, "c1": True}

    steps = views["partial_bytes"]["steps"]
    assert len(steps) >= 4, len(steps)
    for i in range(3):
        assert steps[i] == [], (i, steps[i])
    assert steps[3] and steps[3][0]["id"] == "c0", steps[3]
    _, _, chunks = parse_sse(conn_bytes("partial_bytes", "c0"))
    assert sse_deltas(chunks)["content"] == "one"
    assert views["partial_bytes"]["closed"]["c0"] is True


class Report:
    def __init__(self) -> None:
        self.failures: dict[str, int] = {}
        self.checked: dict[str, int] = {}

    def check(self, group: str, key: str, actual, expected) -> None:
        self.checked[group] = self.checked.get(group, 0) + 1
        if actual != expected:
            print(f"FAIL {group} {key}: mismatch")
            if isinstance(actual, dict) and isinstance(expected, dict):
                for field in sorted(set(actual) | set(expected)):
                    if actual.get(field) != expected.get(field):
                        print(f"  {field}: actual {short(actual.get(field))} expected {short(expected.get(field))}")
            else:
                print(f"  actual {short(actual)} expected {short(expected)}")
            self.failures[group] = self.failures.get(group, 0) + 1


def short(value) -> str:
    text = json.dumps(value, sort_keys=True)
    return text if len(text) <= 600 else text[:600] + "..."


def load_actual(path: Path) -> dict[str, dict]:
    out = {}
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        name, sep, raw = line.partition(" ")
        assert sep, line
        if name.startswith("http."):
            out[name[len("http."):]] = json.loads(raw)
    return out


def prepare(directory: Path) -> None:
    hf.prepare(directory)


CACHE_BLOCK = 64


def check_cache(fx: Fixture, views: dict[str, dict]) -> None:
    assert set(views) == {"cache_hub"}, sorted(views)
    view = views["cache_hub"]
    cold = parse_json_responses(bytes.fromhex(view["conns"]["c0"]))
    warm = parse_json_responses(bytes.fromhex(view["conns"]["c1"]))
    assert len(cold) == 1 and len(warm) == 1, (cold, warm)
    assert cold[0]["status"] == 200 and warm[0]["status"] == 200
    cdoc = cold[0]["json"]
    wdoc = warm[0]["json"]
    assert cdoc["id"] == "chatcmpl-r0" and wdoc["id"] == "chatcmpl-r1"
    assert cdoc["model"] == MODEL and wdoc["model"] == MODEL
    cchoice = cdoc["choices"][0]
    wchoice = wdoc["choices"][0]
    assert cchoice["message"] == wchoice["message"], (cchoice["message"], wchoice["message"])
    assert cchoice["finish_reason"] == wchoice["finish_reason"]
    assert cdoc["usage"] == wdoc["usage"], (cdoc["usage"], wdoc["usage"])
    usage = cdoc["usage"]
    assert usage["completion_tokens"] > 0, usage
    assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"], usage
    status, request = s4.parse_chat_request(fx.bodies["cache-long"])
    assert status == "ok", request
    status, prompt = s4.request_prompt(fx.tok, request)
    assert status == "ok", prompt
    assert len(prompt) == usage["prompt_tokens"], (len(prompt), usage["prompt_tokens"])
    matched = (len(prompt) // CACHE_BLOCK) * CACHE_BLOCK
    if matched >= len(prompt):
        matched -= CACHE_BLOCK
    assert matched >= CACHE_BLOCK, (matched, len(prompt))
    assert view["matched_cold"] == 0, view["matched_cold"]
    assert view["matched_warm"] == matched, (view["matched_warm"], matched)
    assert view["restored"] == matched // CACHE_BLOCK, view
    assert view["hits"] == len(prompt) // CACHE_BLOCK, view
    assert view["misses"] == 1, view
    committed = (len(prompt) + usage["completion_tokens"]) // CACHE_BLOCK
    assert view["stored"] == committed and view["blocks"] == committed, view
    assert view["tokens_cold"] == view["tokens_warm"], (view["tokens_cold"], view["tokens_warm"])
    assert len(view["tokens_cold"]) == usage["completion_tokens"], view
    assert view["guard_ticks"] > 0, view
    assert view["completed"] == 2 and view["aborted"] == 0 and view["failed"] == 0, view
    cfg_hot = s4.MINI_S
    unit = cfg_hot.kv_heads * cfg_hot.head_dim * 4 * 2
    rows_hot = 0
    for kind in cfg_hot.layers:
        rows_hot += min(CACHE_BLOCK, cfg_hot.window) if kind != "full" else CACHE_BLOCK
    block_bytes = rows_hot * unit
    rem = (len(prompt) + usage["completion_tokens"]) % CACHE_BLOCK
    tail_rows = 0
    for kind in cfg_hot.layers:
        tail_rows += min(rem, cfg_hot.window) if kind != "full" else rem
    tail_bytes = tail_rows * unit if rem > 0 else 0
    assert view["hot_cold_blocks"] == committed and view["hot_cold_stored"] == committed, view
    assert view["hot_hits"] == matched // CACHE_BLOCK, view
    assert view["hot_misses"] == 0 and view["hot_promoted"] == 0 and view["hot_evictions"] == 0, view
    assert view["hot_blocks"] == committed, view
    assert view["hot_bytes"] == committed * block_bytes + tail_bytes, view
    # window 2 < block 64: the tail keeps only its last 2 sliding rows so it must not be matched
    assert view["hot_tail_hits"] == 0 and view["hot_tail_tokens"] == 0, view


def check(actual_path: Path) -> int:
    directory = actual_path.parent
    actual = load_actual(actual_path)
    fx = Fixture(directory)
    expected = expected_scenarios(fx)
    rep = Report()
    group = "6/http/transport"
    for name in sorted(expected):
        rep.check(group, name, actual.get(name), expected[name])
    cache = {name: actual[name] for name in actual if name.startswith("cache_")}
    extra = sorted(set(actual) - set(expected) - set(cache))
    if extra:
        print(f"FAIL {group}: unexpected scenarios {extra}")
        rep.failures[group] = rep.failures.get(group, 0) + 1
    semantic_checks = 0
    try:
        check_semantics(actual)
        semantic_checks += 1
    except Exception as exc:
        print(f"FAIL {group} semantics: {exc!r}")
        traceback.print_exc()
        rep.failures[group] = rep.failures.get(group, 0) + 1
    try:
        check_cache(fx, cache)
        semantic_checks += 1
    except Exception as exc:
        print(f"FAIL {group} cache: {exc!r}")
        traceback.print_exc()
        rep.failures[group] = rep.failures.get(group, 0) + 1
    total = sum(rep.checked.values())
    if rep.failures.get(group):
        print(f"{group} FAILED ({rep.failures[group]} failures, {total} exact checks, {semantic_checks} semantic suite)")
        return 1
    print(f"{group} passed ({len(expected)} scenarios, {total} exact checks, {semantic_checks} semantic suite)")
    return 0


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "prepare":
        prepare(Path(sys.argv[2]))
        return 0
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        return check(Path(sys.argv[2]))
    print("usage: http_replay_oracle.py prepare DIR | check ACTUAL", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
