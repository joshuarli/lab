"""XINF-4 oracle: server state machine, batching, streaming and FX contract.

Tooling only: never executed by the candidate. Fixtures use deterministic
fake logits and the tiny mini-s native config; the oracle reuses the
independent tokenizer, template, channel, sampling and ReferenceModel code of
stage3_oracle and adds an independent Python admission model and server loop.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "xinfer" / "reference"))
sys.path.insert(0, str(ROOT / "xinfer" / "native"))
import glimmer as ref  # noqa: E402
import tokenizer as toklib  # noqa: E402
import stage3_oracle as s3  # noqa: E402

SEED4 = b"LAB-2-XINF-4"
MODEL = "fx"
MINI_S = ref.Config("mini-s", 64, 64, 2, 1, 32, 152, ["sliding", "full"], [500000, 0],
                    2, 1e-5, 1e-8, 3.87, 0.19611613513818404, 20.0)

TOOL_BASH = {
    "name": "bash",
    "description": "Run a command.",
    "parameters": json.dumps({"type": "object", "properties": {
        "command": {"type": "string"},
        "timeout": {"type": "integer"},
        "verbose": {"type": "boolean"},
        "ratio": {"type": "number"},
    }}),
}
TOOL_READ = {
    "name": "read",
    "description": "Read a file.",
    "parameters": json.dumps({"type": "object", "properties": {
        "path": {"type": "string"},
    }}),
}


def full_tok() -> toklib.Tokenizer:
    return toklib.Tokenizer(toklib.full_fixture())


# --------------------------------------------------------------------------
# Request parsing oracle


def valid_tool_name(name: str) -> bool:
    return bool(name) and not any(ch in " \n<>|" for ch in name)


def parse_chat_request(text: str) -> tuple[str, object]:
    try:
        raw = json.loads(text)
    except Exception:
        return ("error", "request-json")
    if not isinstance(raw, dict):
        return ("error", "request-schema")

    def bad() -> tuple[str, object]:
        return ("error", "request-schema")

    def opt_str(key):
        v = raw.get(key)
        if v is None:
            return True, ""
        return (isinstance(v, str), v)

    if "model" in raw and raw["model"] is not None and not isinstance(raw["model"], str):
        return bad()
    if "messages" in raw and raw["messages"] is not None:
        if not isinstance(raw["messages"], list):
            return bad()
        for m in raw["messages"]:
            if not isinstance(m, dict) or not isinstance(m.get("role"), str):
                return bad()
            for key in ("content", "reasoning", "recipient"):
                if m.get(key) is not None and not isinstance(m[key], str):
                    return bad()
            if m.get("tool_calls") is not None:
                if not isinstance(m["tool_calls"], list):
                    return bad()
                for call in m["tool_calls"]:
                    if not isinstance(call, dict) or not isinstance(call.get("name"), str):
                        return bad()
                    args = call.get("arguments")
                    if not isinstance(args, dict) or not all(
                            isinstance(k, str) and isinstance(v, str) for k, v in args.items()):
                        return bad()
    if raw.get("stream") is not None and not isinstance(raw["stream"], bool):
        return bad()
    if raw.get("max_tokens") is not None and (isinstance(raw["max_tokens"], bool)
                                             or not isinstance(raw["max_tokens"], int)):
        return bad()
    for key in ("temperature", "top_p"):
        if raw.get(key) is not None and not isinstance(raw[key], float):
            return bad()
    for key in ("top_k", "seed"):
        if raw.get(key) is not None and (isinstance(raw[key], bool) or not isinstance(raw[key], int)):
            return bad()
    if raw.get("stop") is not None:
        if not isinstance(raw["stop"], list) or not all(isinstance(s, str) for s in raw["stop"]):
            return bad()
    if raw.get("reasoning_effort") is not None and not isinstance(raw["reasoning_effort"], str):
        return bad()
    for key in ("preserve_thinking", "enable_thinking"):
        if raw.get(key) is not None and not isinstance(raw[key], bool):
            return bad()
    if raw.get("tools") is not None:
        if not isinstance(raw["tools"], list):
            return bad()
        for tool in raw["tools"]:
            if not isinstance(tool, dict) or not isinstance(tool.get("name"), str) \
                    or not isinstance(tool.get("description"), str) \
                    or not isinstance(tool.get("parameters"), str):
                return bad()
    if raw.get("messages") is None:
        return ("error", "request-schema")
    messages = raw["messages"]
    if len(messages) == 0:
        return ("error", "request-empty-messages")
    max_tokens = raw.get("max_tokens", 64)
    if max_tokens < 0:
        return ("error", "request-max-tokens")
    temperature = raw.get("temperature", 0.0)
    top_p = raw.get("top_p", 1.0)
    top_k = raw.get("top_k", 0)
    if temperature < 0.0:
        return ("error", "sampling-temperature")
    if top_k < 0:
        return ("error", "sampling-top-k")
    if top_p <= 0.0 or top_p > 1.0:
        return ("error", "sampling-top-p")
    seed = raw.get("seed", 1)
    if seed == 0:
        return ("error", "sampling-seed")
    effort = raw.get("reasoning_effort", "high")
    if effort not in ("low", "high"):
        return ("error", "request-effort")
    tools = raw.get("tools") or []
    for tool in tools:
        if not valid_tool_name(tool["name"]) or tool["parameters"] == "":
            return ("error", "request-tools")
    return ("ok", {
        "model": raw.get("model") or "",
        "messages": [
            {k: m[k] for k in ("role", "content", "reasoning", "recipient", "tool_calls") if m.get(k) is not None}
            for m in messages
        ],
        "stream": raw.get("stream", False),
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
        "top_k": top_k,
        "seed": seed,
        "stop": raw.get("stop") or [],
        "reasoning_effort": effort,
        "preserve_thinking": raw.get("preserve_thinking", False),
        "enable_thinking": raw.get("enable_thinking", True),
        "tools": tools,
    })


def request_prompt(tok: toklib.Tokenizer, request: dict) -> tuple[str, object]:
    options = {
        "tools": request["tools"],
        "enable_thinking": request["enable_thinking"],
        "reasoning_effort": request["reasoning_effort"],
        "preserve_thinking": request["preserve_thinking"],
        "add_generation_prompt": True,
    }
    status, value = s3.render_chat(request["messages"], options)
    if status != "ok":
        return ("error", value)
    try:
        ids = tok.encode(value)
    except ValueError as exc:
        if "not in base vocab" in str(exc):
            return ("error", "tokenizer-char")
        raise
    return ("ok", ids)


# --------------------------------------------------------------------------
# Admission oracle


class PyAdmission:
    def __init__(self, slots):
        self.slots = slots
        self.waiting = []
        self.prefilling = []
        self.running = []
        self.aborting = []

    def start(slots):
        if slots < 1:
            return ("error", "slots", None)
        return ("ok", None, PyAdmission(slots))

    def submit(self, id, n):
        if id in self.waiting or id in self.prefilling or id in self.running:
            return "exists"
        if len(self.waiting) >= max(4 * self.slots, 32):
            return "queue-full"
        if n < 1:
            return "empty-prompt"
        self.waiting.append(id)
        return "ok"

    def abort(self, id):
        if id not in self.aborting:
            self.aborting.append(id)

    def step(self, paused, over):
        aborted = []
        for id in self.aborting:
            for queue in (self.waiting, self.prefilling, self.running):
                if id in queue:
                    queue.remove(id)
                    aborted.append(id)
        self.aborting = []
        admitted = []
        while self.waiting and len(self.prefilling) + len(self.running) < self.slots:
            if (self.prefilling or self.running) and (paused or over):
                break
            admitted.append(self.waiting.pop(0))
            self.prefilling.append(admitted[-1])
        return aborted, admitted

    def prefilled(self, id):
        if id not in self.prefilling:
            return "not-prefilling"
        self.prefilling.remove(id)
        self.running.append(id)
        return "ok"

    def finish(self, id):
        if id not in self.running:
            return "not-running"
        self.running.remove(id)
        return "ok"

    def fail_all(self):
        failed = self.running + self.prefilling + self.waiting
        self.waiting = []
        self.prefilling = []
        self.running = []
        return failed


# --------------------------------------------------------------------------
# Server oracle


def to_recipient(head: str) -> str | None:
    def is_word(b: int) -> bool:
        return (48 <= b <= 57) or (65 <= b <= 90) or (97 <= b <= 122) or b == 95

    data = head.encode()
    n = len(data)
    start = 0
    while start + 3 <= n:
        if data[start:start + 3] == b"to=":
            boundary = start == 0 or not is_word(data[start - 1])
            if boundary:
                end = start + 3
                while end < n and data[end] not in (32, 9, 10, 13, 60):
                    end += 1
                if end > start + 3:
                    return data[start + 3:end].decode()
        start += 1
    return None


def coerce_argument(raw: str, kind: str) -> str:
    if kind == "string":
        return json.dumps(raw)
    trimmed = raw.strip()
    if kind == "boolean":
        if trimmed == "true":
            return "true"
        if trimmed == "false":
            return "false"
        return json.dumps(raw)
    if kind == "integer":
        try:
            int(trimmed)
            return trimmed
        except ValueError:
            return json.dumps(raw)
    if kind == "number":
        try:
            int(trimmed)
            return trimmed
        except ValueError:
            pass
        try:
            float(trimmed)
            return trimmed
        except ValueError:
            return json.dumps(raw)
    return json.dumps(raw)


def schema_type(tools_map: dict, tool_name: str, param: str) -> str:
    parameters = tools_map.get(tool_name)
    if not isinstance(parameters, dict):
        return ""
    properties = parameters.get("properties")
    if not isinstance(properties, dict):
        return ""
    entry = properties.get(param)
    if not isinstance(entry, dict):
        return ""
    kind = entry.get("type")
    return kind if isinstance(kind, str) else ""


def tool_doc(tools: list[dict]) -> dict:
    out = {}
    for tool in tools:
        try:
            out[tool["name"]] = json.loads(tool["parameters"])
        except Exception:
            pass
    return out


def extract_tool_calls(raw_text: str, request_id: str, tools: list[dict]) -> list[dict]:
    tools_map = tool_doc(tools)
    markers = ["<|eom|>", "<|eot|>", "<|end_of_text|>", "<|start|>"]
    calls = []
    pos = 0
    while True:
        message_at = raw_text.find("<|message|>", pos)
        if message_at < 0:
            break
        header_start = pos
        start_at = raw_text.find("<|start|>", pos)
        if start_at >= 0 and start_at < message_at:
            header_start = start_at + 9
        header = raw_text[header_start:message_at]
        recipient = to_recipient(header)
        body_start = message_at + 11
        body_end = len(raw_text)
        for marker in markers:
            at = raw_text.find(marker, body_start)
            if at >= 0 and at < body_end:
                body_end = at
        if recipient is not None and recipient not in ("self", "user") and body_end > body_start:
            body = raw_text[body_start:body_end]
            index = 0
            while True:
                found = body.find('<atem:invoke name="', index)
                if found < 0:
                    break
                name_start = found + len('<atem:invoke name="')
                quote = body.find('"', name_start)
                if quote < 0:
                    break
                name = body[name_start:quote]
                gt = body.find(">", quote)
                if gt < 0:
                    break
                inner_start = gt + 1
                end = body.find("</atem:invoke>", inner_start)
                if end < 0:
                    end = len(body)
                inner = body[inner_start:end]
                args = {}
                p = 0
                while True:
                    param_found = inner.find('<atem:parameter name="', p)
                    if param_found < 0:
                        break
                    pstart = param_found + len('<atem:parameter name="')
                    pquote = inner.find('"', pstart)
                    if pquote < 0:
                        break
                    pname = inner[pstart:pquote]
                    pgt = inner.find(">", pquote)
                    if pgt < 0:
                        break
                    vstart = pgt + 1
                    vend = inner.find("</atem:parameter>", vstart)
                    if vend < 0:
                        vend = len(inner)
                    raw = inner[vstart:vend]
                    kind = schema_type(tools_map, name, pname)
                    args[pname] = coerce_argument(raw, kind)
                    p += 0
                    p = vend + len("</atem:parameter>")
                args_json = "{" + ",".join(json.dumps(k) + ":" + args[k] for k in sorted(args)) + "}"
                calls.append({
                    "id": f"call_{request_id}_{len(calls)}",
                    "type": "function",
                    "function": {"name": name, "arguments": args_json},
                })
                if end >= len(body):
                    break
                index = end + len("</atem:invoke>")
        if body_end >= len(raw_text):
            break
        pos = body_end
    return calls


def compact(value) -> str:
    return json.dumps(value, separators=(",", ":"), sort_keys=True)


def sse(frame_json: str) -> str:
    return "data: " + frame_json + "\n\n"


def frame_role(id: str, model: str) -> str:
    return sse(compact({"id": "chatcmpl-" + id, "object": "chat.completion.chunk", "model": model,
                        "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}]}))


def frame_content(id: str, model: str, text: str) -> str:
    return sse(compact({"id": "chatcmpl-" + id, "object": "chat.completion.chunk", "model": model,
                        "choices": [{"index": 0, "delta": {"content": text}, "finish_reason": None}]}))


def frame_reasoning(id: str, model: str, text: str) -> str:
    return sse(compact({"id": "chatcmpl-" + id, "object": "chat.completion.chunk", "model": model,
                        "choices": [{"index": 0, "delta": {"reasoning_content": text}, "finish_reason": None}]}))


def frame_tools(id: str, model: str, calls: list[dict]) -> str:
    deltas = []
    for index, call in enumerate(calls):
        deltas.append({"index": index, "id": call["id"], "type": "function", "function": call["function"]})
    return sse(compact({"id": "chatcmpl-" + id, "object": "chat.completion.chunk", "model": model,
                        "choices": [{"index": 0, "delta": {"tool_calls": deltas}, "finish_reason": None}]}))


def frame_final(id: str, model: str, reason: str, prompt_tokens: int, completion_tokens: int) -> str:
    return sse(compact({
        "choices": [{"delta": {}, "finish_reason": reason, "index": 0}],
        "id": "chatcmpl-" + id,
        "model": model,
        "object": "chat.completion.chunk",
        "usage": {"completion_tokens": completion_tokens, "prompt_tokens": prompt_tokens,
                  "total_tokens": prompt_tokens + completion_tokens},
    }))


def frame_done() -> str:
    return "data: [DONE]\n\n"


def error_document(code: str) -> str:
    return compact({"error": {"message": code, "type": "invalid_request_error"}})


def server_error_document(code: str) -> str:
    return compact({"error": {"message": code, "type": "server_error"}})


def frame_error(code: str) -> str:
    return sse(error_document(code))


def think_feed(state: dict, text: str) -> tuple[dict, list[tuple[str, str]]]:
    buffer = state["pending"] + text
    open_think = state["open"]
    deltas = []
    while True:
        first = -1
        marker = ""
        opens = False
        idx = buffer.find("<think>")
        if idx >= 0:
            first = idx
            marker = "<think>"
            opens = True
        idx = buffer.find("</think>")
        if idx >= 0 and (first < 0 or idx < first):
            first = idx
            marker = "</think>"
            opens = False
        if first < 0:
            break
        kind = "reasoning" if open_think else "content"
        if first > 0:
            deltas.append((kind, buffer[:first]))
        open_think = opens
        buffer = buffer[first + len(marker):]
    keep = 0
    n = len(buffer)
    size = min(n, 7)
    while size > 0 and keep == 0:
        suffix = buffer[n - size:]
        if "<think>".startswith(suffix) or "</think>".startswith(suffix):
            keep = size
        size -= 1
    ready = buffer[:n - keep]
    pending = buffer[n - keep:]
    kind = "reasoning" if open_think else "content"
    if ready:
        deltas.append((kind, ready))
    return {"open": open_think, "pending": pending}, deltas


def think_flush(state: dict) -> tuple[dict, list[tuple[str, str]]]:
    kind = "reasoning" if state["open"] else "content"
    deltas = [(kind, state["pending"])] if state["pending"] else []
    return {"open": state["open"], "pending": ""}, deltas


def split_text(text: str) -> tuple[str, str]:
    state, deltas = think_feed({"open": False, "pending": ""}, text)
    state, tail = think_flush(state)
    reasoning = "".join(t for k, t in deltas + tail if k == "reasoning")
    content = "".join(t for k, t in deltas + tail if k == "content")
    return reasoning, content


def finish_reason_of(reason: str) -> str:
    if reason == "max-tokens":
        return "length"
    if reason == "tool_calls":
        return "tool_calls"
    if reason == "aborted":
        return "aborted"
    if reason == "server-error":
        return "error"
    return "stop"


class PyServer:
    def __init__(self, tok, mode, device, cfg, chunk, slots, fake_logits=None, vocab=None):
        self.tok = tok
        self.mode = mode
        self.device = device
        self.cfg = cfg
        self.chunk = chunk
        self.model = MODEL
        self.eos = [tok.special["<|eot|>"], tok.special["<|end_of_text|>"]]
        self.fake_logits = fake_logits or {}
        self.admit = PyAdmission(slots)
        self.requests = {}
        self.outbox = []
        self.completed = 0
        self.aborted = 0
        self.failed = 0
        self.generated = 0
        self.llm = s3.ReferenceModel(cfg, seed=SEED4) if mode == "native" else None

    def push(self, id, is_stream, frame, final):
        self.outbox.append({"id": id, "stream": is_stream, "frame": frame, "final": final})

    def take(self):
        out = self.outbox
        self.outbox = []
        return out

    def submit(self, id, body):
        status, value = parse_chat_request(body)
        if status == "error":
            return value
        request = value
        if request["model"] != self.model:
            return "request-model"
        status, prompt = request_prompt(self.tok, request)
        if status == "error":
            return prompt
        code = self.admit.submit(id, len(prompt))
        if code != "ok":
            return code
        splitter = s3.Splitter()
        gen = {
            "tokens": [], "cache": None, "logits": [], "rng": request["seed"],
            "detok": toklib.Streaming(self.tok), "splitter": splitter,
            "committed": "", "pending": "", "pending_prompt": prompt, "step": 0,
        }
        if self.llm is not None:
            gen["cache"] = self.llm.cache()
        self.requests[id] = {
            "request": request, "prompt_len": len(prompt), "gen": gen, "role_sent": False,
            "sent": "", "think": {"open": False, "pending": ""}, "raw_text": "", "step": 0,
            "closed": False, "finish_reason": "", "completion_tokens": 0,
        }
        return None

    def cancel(self, id):
        self.admit.abort(id)

    def _drain_think(self, id, slot, text):
        feed_state, deltas = think_feed(slot["think"], text)
        slot["think"] = feed_state
        if slot["request"]["stream"]:
            for kind, chunk in deltas:
                frame = frame_reasoning(id, self.model, chunk) if kind == "reasoning" else frame_content(id, self.model, chunk)
                self.push(id, True, frame, False)

    def _flush_think(self, id, slot):
        state, deltas = think_flush(slot["think"])
        slot["think"] = state
        if slot["request"]["stream"]:
            for kind, chunk in deltas:
                frame = frame_reasoning(id, self.model, chunk) if kind == "reasoning" else frame_content(id, self.model, chunk)
                self.push(id, True, frame, False)

    def _finalize(self, id, internal_reason, final_text):
        slot = self.requests[id]
        if slot["closed"]:
            return
        if final_text.startswith(slot["sent"]):
            extra = final_text[len(slot["sent"]):]
        else:
            extra = final_text
        self._drain_think(id, slot, extra)
        slot["sent"] = final_text
        self._flush_think(id, slot)
        reason = internal_reason
        calls = []
        if internal_reason not in ("aborted", "server-error"):
            calls = extract_tool_calls(slot["raw_text"], id, slot["request"]["tools"])
            if calls and internal_reason in ("stop-token", "stop-string"):
                reason = "tool_calls"
        finish = finish_reason_of(reason)
        slot["closed"] = True
        slot["finish_reason"] = finish
        if slot["request"]["stream"]:
            if calls:
                self.push(id, True, frame_tools(id, self.model, calls), False)
            if internal_reason == "aborted":
                self.push(id, True, frame_final(id, self.model, "aborted", slot["prompt_len"], slot["completion_tokens"]), False)
            elif internal_reason == "server-error":
                self.push(id, True, frame_error("server-error"), False)
            else:
                self.push(id, True, frame_final(id, self.model, finish, slot["prompt_len"], slot["completion_tokens"]), True)
            self.push(id, True, frame_done(), True)
        else:
            if internal_reason == "aborted":
                self.push(id, False, server_error_document("aborted"), True)
            elif internal_reason == "server-error":
                self.push(id, False, server_error_document("server-error"), True)
            else:
                reasoning, content = split_text(final_text)
                message = {"role": "assistant", "content": content,
                           "reasoning_content": reasoning if reasoning else None,
                           "tool_calls": calls if calls else None}
                usage = {"prompt_tokens": slot["prompt_len"], "completion_tokens": slot["completion_tokens"],
                         "total_tokens": slot["prompt_len"] + slot["completion_tokens"]}
                doc = {"id": "chatcmpl-" + id, "object": "chat.completion", "model": self.model,
                       "choices": [{"index": 0, "message": message, "finish_reason": finish}], "usage": usage}
                self.push(id, False, json.dumps(doc, separators=(",", ":"), sort_keys=True), True)
        if self.admit.finish(id) != "ok":
            self.admit.waiting = [x for x in self.admit.waiting if x != id]
            self.admit.prefilling = [x for x in self.admit.prefilling if x != id]
            self.admit.running = [x for x in self.admit.running if x != id]
        if internal_reason == "aborted":
            self.aborted += 1
        else:
            self.completed += 1
        if internal_reason == "server-error":
            self.failed += 1

    def _close(self, id, internal_reason):
        slot = self.requests.get(id)
        if slot is None or slot["closed"]:
            return
        if internal_reason in ("aborted", "server-error"):
            self._finalize(id, internal_reason, "")
            return
        gen = slot["gen"]
        if internal_reason == "stop-string":
            text = gen["committed"]
        else:
            s, v = gen["splitter"].finish()
            text = gen["committed"] + gen["pending"] + s
            gen["pending"] = ""
        self._finalize(id, internal_reason, text)

    def tick(self, paused=False, over_limit=False):
        aborted, admitted = self.admit.step(paused, over_limit)
        for id in aborted:
            self._close(id, "aborted")
        running_ids = list(self.admit.running)
        prefilling_ids = list(self.admit.prefilling)
        for id in prefilling_ids:
            slot = self.requests.get(id)
            if slot is None or slot["closed"]:
                continue
            gen = slot["gen"]
            req = slot["request"]
            if not slot["role_sent"]:
                if req["stream"]:
                    self.push(id, True, frame_role(id, self.model), False)
                slot["role_sent"] = True
            if self.mode == "fake":
                script = self.fake_logits.get(id)
                if script is None or slot["step"] >= len(script):
                    self._close(id, "server-error")
                    continue
                gen["logits"] = list(script[slot["step"]])
                slot["step"] += 1
                gen["pending_prompt"] = []
            else:
                pending = gen["pending_prompt"]
                size = min(self.chunk, len(pending))
                piece = pending[:size]
                for token in piece:
                    gen["logits"] = self.llm.step(token, gen["cache"])
                gen["pending_prompt"] = pending[size:]
            if len(gen["pending_prompt"]) == 0:
                self.admit.prefilled(id)
        tokens_by = {}
        reasons = {}
        decode_ids = []
        for id in running_ids:
            slot = self.requests.get(id)
            if slot is None or slot["closed"]:
                continue
            gen = slot["gen"]
            req = slot["request"]
            if len(gen["tokens"]) >= req["max_tokens"]:
                reasons[id] = "max-tokens"
                continue
            if len(gen["logits"]) == 0:
                reasons[id] = "server-error"
                continue
            token, rng = s3.sample(gen["logits"], req["temperature"], req["top_k"], req["top_p"], gen["rng"])
            gen["rng"] = rng
            if token in self.eos:
                reasons[id] = "stop-token"
                continue
            if token < 0 or token >= self.cfg.vocab:
                reasons[id] = "server-error"
                continue
            tokens_by[id] = token
            decode_ids.append(id)
        next_lanes = []
        for id in decode_ids:
            slot = self.requests[id]
            gen = slot["gen"]
            if self.mode == "native":
                next_lanes.append(self.llm.step(tokens_by[id], gen["cache"]))
            else:
                script = self.fake_logits.get(id)
                logits = []
                if script is not None and slot["step"] < len(script):
                    logits = list(script[slot["step"]])
                slot["step"] += 1
                next_lanes.append(logits)
        for id in running_ids:
            if id in tokens_by:
                slot = self.requests.get(id)
                if slot is None or slot["closed"]:
                    continue
                gen = slot["gen"]
                req = slot["request"]
                token = tokens_by[id]
                lane_index = decode_ids.index(id)
                gen["logits"] = next_lanes[lane_index]
                gen["tokens"].append(token)
                slot["completion_tokens"] += 1
                self.generated += 1
                slot["raw_text"] += self.tok.segment(token)
                delta = gen["detok"].add(token)
                _stream_delta, visible_delta = gen["splitter"].feed(delta)
                gen["pending"] += visible_delta
                stop_at = s3.earliest_stop(gen["pending"], req["stop"])
                if stop_at >= 0:
                    gen["committed"] += gen["pending"][:stop_at]
                    gen["pending"] = ""
                    self._close(id, "stop-string")
                    continue
                keep = s3.stop_suffix_len(gen["pending"], req["stop"])
                if len(gen["pending"]) > keep:
                    gen["committed"] += gen["pending"][:len(gen["pending"]) - keep]
                    gen["pending"] = gen["pending"][len(gen["pending"]) - keep:]
                new_committed = gen["committed"]
                if new_committed.startswith(slot["sent"]) and len(new_committed) > len(slot["sent"]):
                    extra = new_committed[len(slot["sent"]):]
                    slot["sent"] = new_committed
                    self._drain_think(id, slot, extra)
                if len(gen["tokens"]) >= req["max_tokens"]:
                    self._close(id, "max-tokens")
            elif id in reasons:
                self._close(id, reasons[id])

    def fail_all(self):
        failed = self.admit.fail_all()
        for id in failed:
            self._close(id, "server-error")
        return failed


# --------------------------------------------------------------------------
# Fixtures


def logits_for(token: int, vocab: int = 152, boost: float = 6.0) -> list[float]:
    return [boost if i == token else 0.0 for i in range(vocab)]


def varied_logits() -> list[float]:
    import math
    return [round(math.sin(i * 0.7 + 0.1) * 3.0, 3) for i in range(152)]


def eot_boost(eot: int) -> list[float]:
    return [50.0 if i == eot else 3.0 for i in range(152)]


def build_script(tok: toklib.Tokenizer, prompt_len: int, chunk: int, tokens: list[int]) -> list[list[float]]:
    return [logits_for(t) for t in tokens]


def parse_cases() -> list[dict]:
    valid_msg = [{"role": "user", "content": "hi"}]
    minimal = {"model": MODEL, "messages": valid_msg}
    fx_body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You are a helper."},
            {"role": "user", "content": "ace"},
            {"role": "assistant", "content": "ok.", "reasoning": "why"},
            {"role": "user", "content": "again"},
        ],
        "stream": True,
        "max_tokens": 8,
        "temperature": 0.0,
        "top_p": 0.95,
        "top_k": 20,
        "seed": 7,
        "stop": ["zz"],
        "reasoning_effort": "low",
        "preserve_thinking": True,
        "enable_thinking": True,
        "tools": [TOOL_BASH],
    }
    bad = []
    bad.append(("json", "{not json"))
    bad.append(("schema-array", "[]"))
    bad.append(("schema-missing-messages", json.dumps({"model": MODEL})))
    bad.append(("schema-temperature-int", json.dumps({"model": MODEL, "messages": valid_msg, "temperature": 1})))
    bad.append(("schema-stream", json.dumps({"model": MODEL, "messages": valid_msg, "stream": "yes"})))
    bad.append(("empty-messages", json.dumps({"model": MODEL, "messages": []})))
    bad.append(("max-tokens", json.dumps({"model": MODEL, "messages": valid_msg, "max_tokens": -1})))
    bad.append(("temperature", json.dumps({"model": MODEL, "messages": valid_msg, "temperature": -0.5})))
    bad.append(("top-k", json.dumps({"model": MODEL, "messages": valid_msg, "top_k": -1})))
    bad.append(("top-p-zero", json.dumps({"model": MODEL, "messages": valid_msg, "top_p": 0.0})))
    bad.append(("top-p-high", json.dumps({"model": MODEL, "messages": valid_msg, "top_p": 2.0})))
    bad.append(("seed", json.dumps({"model": MODEL, "messages": valid_msg, "seed": 0})))
    bad.append(("effort", json.dumps({"model": MODEL, "messages": valid_msg, "reasoning_effort": "medium"})))
    bad.append(("tools-name", json.dumps({"model": MODEL, "messages": valid_msg,
                                          "tools": [{"name": "bad name", "description": "d", "parameters": "{}"}]})))
    bad.append(("tools-params", json.dumps({"model": MODEL, "messages": valid_msg,
                                            "tools": [{"name": "ok", "description": "d", "parameters": ""}]})))
    cases = [
        {"name": "defaults", "body": json.dumps(minimal)},
        {"name": "fx", "body": json.dumps(fx_body)},
        {"name": "tools", "body": json.dumps({"model": MODEL, "messages": valid_msg,
                                              "tools": [TOOL_BASH, TOOL_READ]})},
    ]
    for name, body in bad:
        cases.append({"name": "bad-" + name, "body": body})
    return cases


def server_bodies() -> dict[str, str]:
    def body(**kw):
        base = {"model": MODEL, "messages": [{"role": "user", "content": "ace"}]}
        base.update(kw)
        return json.dumps(base)

    tools = [TOOL_BASH, TOOL_READ]
    return {
        "basic": body(),
        "stream": body(stream=True),
        "basic-eot": body(stream=False, max_tokens=64),
        "stop": body(stream=True, max_tokens=32, stop=["lo wo"]),
        "max2": body(stream=True, max_tokens=2),
        "eom": body(stream=True, max_tokens=64),
        "sampled": body(stream=True, temperature=0.7, top_k=8, top_p=0.95, seed=5, max_tokens=5),
        "sampled-doc": body(stream=False, temperature=0.7, top_k=8, top_p=0.9, seed=5, max_tokens=5),
        "tools1": body(stream=True, max_tokens=256, tools=tools),
        "tools2": body(stream=False, max_tokens=256, tools=tools),
        "tools3": body(stream=True, max_tokens=256, tools=tools),
        "tools4": body(stream=False, max_tokens=256, tools=tools),
        "tools5": body(stream=False, max_tokens=256, tools=tools),
        "fx": json.dumps({
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "You are a helper."},
                {"role": "user", "content": "ace"},
                {"role": "assistant", "content": "ok.", "reasoning": "why"},
                {"role": "user", "content": "again"},
            ],
            "stream": True,
            "max_tokens": 64,
            "temperature": 0.0,
            "top_p": 0.95,
            "top_k": 20,
            "seed": 7,
            "stop": ["zz"],
            "reasoning_effort": "low",
            "preserve_thinking": True,
            "enable_thinking": True,
            "tools": [TOOL_BASH],
        }),
        "fx-doc": json.dumps({
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "You are a helper."},
                {"role": "user", "content": "ace"},
                {"role": "assistant", "content": "ok.", "reasoning": "why"},
                {"role": "user", "content": "again"},
            ],
            "stream": False,
            "max_tokens": 64,
            "temperature": 0.0,
            "top_p": 0.95,
            "top_k": 20,
            "seed": 7,
            "stop": ["zz"],
            "reasoning_effort": "low",
            "preserve_thinking": True,
            "enable_thinking": True,
            "tools": [TOOL_BASH],
        }),
        "wrong-model": json.dumps({"model": "other", "messages": [{"role": "user", "content": "hi"}]}),
        "bad-role": json.dumps({"model": MODEL, "messages": [{"role": "bogus", "content": "x"}]}),
        "bad-char": json.dumps({"model": MODEL, "messages": [{"role": "user", "content": "omega \u03a9"}]}),
        "native1": json.dumps({"model": MODEL, "messages": [{"role": "user", "content": "Hello."}],
                               "stream": False, "max_tokens": 4, "temperature": 0.0}),
        "native2": json.dumps({"model": MODEL, "messages": [
            {"role": "system", "content": "You are a helper."},
            {"role": "user", "content": "ace"},
        ], "tools": [TOOL_BASH], "reasoning_effort": "low", "stream": True, "max_tokens": 5,
            "temperature": 0.0}),
        "native3": json.dumps({"model": MODEL, "messages": [{"role": "user", "content": "name"}],
                               "stream": False, "max_tokens": 4, "temperature": 0.7, "top_k": 8,
                               "top_p": 0.95, "seed": 5}),
    }


STREAM_SCRIPT_TEXTS = {
    "s1": "<|start|>assistant to=self<|message|>think<|eom|><|start|>assistant<|message|>hello<|eom|><|eot|>",
    "s2": "<|start|>assistant to=self<|message|>think<|eom|><|start|>assistant<|message|>hello<|eom|><|eot|>",
    "s3": "<|start|>assistant<|message|>hello world<|eot|>",
    "s4": "<|start|>assistant<|message|>abcdef<|eot|>",
    "s5": "<|start|>assistant to=user<|message|>one<|eom|><|start|>assistant<|message|>two<|end_of_text|>",
}


def tool_raw_texts() -> dict[str, str]:
    return {
        "t1": '<|start|>assistant to=bash<|message|><atem:invoke name="bash"><atem:parameter name="command">ls -la</atem:parameter><atem:parameter name="timeout">12</atem:parameter><atem:parameter name="verbose">true</atem:parameter><atem:parameter name="ratio">0.5</atem:parameter><atem:parameter name="extra">raw</atem:parameter></atem:invoke><|eom|><|eot|>',
        "t2": '<|start|>assistant to=bash<|message|><atem:invoke name="bash"><atem:parameter name="command">ls -la</atem:parameter><atem:parameter name="timeout">12</atem:parameter><atem:parameter name="verbose">true</atem:parameter><atem:parameter name="ratio">0.5</atem:parameter><atem:parameter name="extra">raw</atem:parameter></atem:invoke><|eom|><|eot|>',
        "t3": '<|start|>assistant to=self<|message|>try <atem:invoke name="bash"><atem:parameter name="command">rm</atem:parameter></atem:invoke><|eom|><|start|>assistant to=user<|message|>quote <atem:invoke name="read"><atem:parameter name="path">x</atem:parameter></atem:invoke><|eom|><|start|>assistant to=read<|message|><atem:invoke name="read"><atem:parameter name="path">a.txt</atem:parameter></atem:invoke><|eom|><|eot|>',
        "t4": '<|start|>assistant to=bash<|message|><atem:invoke name="bash"><atem:parameter name="command">echo 1</atem:parameter></atem:invoke><atem:invoke name="bash"><atem:parameter name="verbose">false</atem:parameter></atem:invoke><|eom|><|eot|>',
        "t5": '<|start|>assistant to=bash<|message|><atem:invoke name="bash"><atem:parameter name="command">tail<|eom|><|eot|>',
    }


FX_SCRIPT_TEXT = "<|start|>assistant to=self<|message|>r<|eom|><|start|>assistant<|message|>a<|eom|><|eot|>"


def admission_trace() -> list[dict]:
    basic = {
        "name": "basic",
        "slots": 2,
        "ops": [
            {"op": "submit", "id": "w1", "n": 3, "paused": False, "over": False},
            {"op": "abort", "id": "ghost", "n": 0, "paused": False, "over": False},
            {"op": "submit", "id": "ghost", "n": 2, "paused": False, "over": False},
            {"op": "submit", "id": "w2", "n": 3, "paused": False, "over": False},
            {"op": "submit", "id": "w3", "n": 0, "paused": False, "over": False},
            {"op": "submit", "id": "w4", "n": 4, "paused": False, "over": False},
            {"op": "submit", "id": "w4", "n": 4, "paused": False, "over": False},
            {"op": "step", "id": "", "n": 0, "paused": False, "over": False},
            {"op": "submit", "id": "w5", "n": 5, "paused": False, "over": False},
            {"op": "abort", "id": "w1", "n": 0, "paused": False, "over": False},
            {"op": "abort", "id": "w3", "n": 0, "paused": False, "over": False},
            {"op": "abort", "id": "w4", "n": 0, "paused": False, "over": False},
            {"op": "step", "id": "", "n": 0, "paused": False, "over": False},
            {"op": "submit", "id": "w6", "n": 6, "paused": False, "over": False},
            {"op": "prefilled", "id": "w2", "n": 0, "paused": False, "over": False},
            {"op": "prefilled", "id": "w2", "n": 0, "paused": False, "over": False},
            {"op": "submit", "id": "w7", "n": 7, "paused": False, "over": False},
            {"op": "step", "id": "", "n": 0, "paused": False, "over": False},
            {"op": "abort", "id": "w2", "n": 0, "paused": False, "over": False},
            {"op": "abort", "id": "w6", "n": 0, "paused": False, "over": False},
            {"op": "step", "id": "", "n": 0, "paused": False, "over": False},
            {"op": "prefilled", "id": "w7", "n": 0, "paused": False, "over": False},
            {"op": "finish", "id": "w7", "n": 0, "paused": False, "over": False},
            {"op": "finish", "id": "w7", "n": 0, "paused": False, "over": False},
            {"op": "step", "id": "", "n": 0, "paused": True, "over": False},
            {"op": "step", "id": "", "n": 0, "paused": False, "over": True},
            {"op": "step", "id": "", "n": 0, "paused": False, "over": False},
        ],
    }
    wide_ops = []
    for i in range(36):
        wide_ops.append({"op": "submit", "id": f"x{i}", "n": 1, "paused": False, "over": False})
    wide_ops.append({"op": "submit", "id": "x36", "n": 1, "paused": False, "over": False})
    wide_ops.append({"op": "submit", "id": "x36", "n": 1, "paused": False, "over": False})
    wide_ops.append({"op": "step", "id": "", "n": 0, "paused": False, "over": False})
    wide_ops.append({"op": "prefilled", "id": "x0", "n": 0, "paused": False, "over": False})
    wide_ops.append({"op": "abort", "id": "x1", "n": 0, "paused": False, "over": False})
    wide_ops.append({"op": "abort", "id": "x2", "n": 0, "paused": False, "over": False})
    wide_ops.append({"op": "step", "id": "", "n": 0, "paused": False, "over": False})
    wide_ops.append({"op": "step", "id": "", "n": 0, "paused": False, "over": False})
    wide_ops.append({"op": "prefilled", "id": "x3", "n": 0, "paused": False, "over": False})
    wide_ops.append({"op": "fail", "id": "", "n": 0, "paused": False, "over": False})
    wide_ops.append({"op": "step", "id": "", "n": 0, "paused": False, "over": False})
    wide = {"name": "wide", "slots": 9, "ops": wide_ops}
    return [basic, wide]


def admission_rows(trace: dict) -> list[dict]:
    ad = PyAdmission(trace["slots"])
    rows = []
    for op in trace["ops"]:
        result = "ok"
        first = []
        second = []
        kind = op["op"]
        if kind == "submit":
            result = ad.submit(op["id"], op["n"])
        elif kind == "abort":
            ad.abort(op["id"])
        elif kind == "step":
            first, second = ad.step(op["paused"], op["over"])
        elif kind == "prefilled":
            result = ad.prefilled(op["id"])
        elif kind == "finish":
            result = ad.finish(op["id"])
        elif kind == "fail":
            first = ad.fail_all()
        rows.append({"result": result, "first": first, "second": second,
                     "waiting": ad.waiting[:], "prefilling": ad.prefilling[:], "running": ad.running[:]})
    return rows


def admission_asserts(traces: list[dict], outputs: list[list[dict]]) -> None:
    codes = set()
    multi_abort = False
    fail_three = False
    prefilling_abort = False
    running_abort = False
    for trace, rows in zip(traces, outputs):
        ad = PyAdmission(trace["slots"])
        for op, row in zip(trace["ops"], rows):
            codes.add(row["result"])
            kind = op["op"]
            if kind == "submit":
                ad.submit(op["id"], op["n"])
            elif kind == "abort":
                if op["id"] in ad.prefilling:
                    prefilling_abort = True
                if op["id"] in ad.running:
                    running_abort = True
                ad.abort(op["id"])
            elif kind == "step":
                first, _ = ad.step(op["paused"], op["over"])
                if len(first) >= 2:
                    multi_abort = True
            elif kind == "prefilled":
                ad.prefilled(op["id"])
            elif kind == "finish":
                ad.finish(op["id"])
            elif kind == "fail":
                if all(len(q) > 0 for q in (ad.waiting, ad.prefilling, ad.running)):
                    fail_three = True
                ad.fail_all()
    if "queue-full" not in codes:
        raise AssertionError("admission traces never hit queue-full")
    if not multi_abort:
        raise AssertionError("admission traces never abort two requests in one tick")
    if not (prefilling_abort and running_abort):
        raise AssertionError("admission traces never abort a prefilling and a running request")
    if not fail_three:
        raise AssertionError("admission traces never fail_all with waiting, prefilling and running occupied")


def prepare(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    toklib.write_fixture(directory, "tok-gen", toklib.gen_fixture())
    toklib.write_fixture(directory, "tok-full", toklib.full_fixture())
    ref.export(MINI_S, SEED4, directory)
    (directory / "parse_cases.json").write_text(json.dumps(parse_cases()) + "\n")
    bodies = server_bodies()
    (directory / "bodies.json").write_text(json.dumps(bodies) + "\n")
    (directory / "admission_trace.json").write_text(json.dumps(admission_trace()) + "\n")
    tok = full_tok()
    chunk = 64

    def prompt_len(body: str) -> int:
        status, req = parse_chat_request(body)
        assert status == "ok", (body, req)
        status2, prompt = request_prompt(tok, req)
        assert status2 == "ok", (body, prompt)
        return len(prompt)

    def script_for(body_name: str, text: str) -> list[list[float]]:
        n = prompt_len(bodies[body_name])
        return build_script(tok, n, chunk, tok.encode(text))

    streaming_scripts = {}
    streaming_bodies = {}
    for key, body_name, text_key in [
        ("s1", "stream", "s1"), ("s2", "basic-eot", "s2"), ("s3", "stop", "s3"),
        ("s4", "max2", "s4"), ("s5", "eom", "s5"),
    ]:
        streaming_scripts[key] = script_for(body_name, STREAM_SCRIPT_TEXTS[text_key])
        streaming_bodies[key] = bodies[body_name]
    eot = tok.special["<|eot|>"]
    varied_frames = 3
    for key, body_name in [("s6", "sampled"), ("s7", "sampled-doc")]:
        streaming_scripts[key] = [varied_logits()] * varied_frames + [eot_boost(eot)]
        streaming_bodies[key] = bodies[body_name]

    tools_scripts = {}
    tools_bodies = {}
    for idx, key in enumerate(["t1", "t2", "t3", "t4", "t5"], start=1):
        self_key = f"tools{idx}"
        tools_scripts[key] = script_for(self_key, tool_raw_texts()[key])
        tools_bodies[key] = bodies[self_key]
    fx_script = script_for("fx", FX_SCRIPT_TEXT)
    fx_doc_script = script_for("fx-doc", FX_SCRIPT_TEXT)

    fake = {
        "bodies": bodies,
        "streaming": {"chunk": chunk, "slots": 2, "scripts": streaming_scripts, "bodies": streaming_bodies},
        "tools": {"chunk": chunk, "slots": 1, "scripts": tools_scripts, "bodies": tools_bodies},
        "fx": {"chunk": chunk, "slots": 1, "scripts": {"fx": fx_script, "fx-doc": fx_doc_script},
               "bodies": {"fx": bodies["fx"], "fx-doc": bodies["fx-doc"]}},
        "scheduler": {
            "slots": 2, "chunk": 2, "ticks": 14,
            "paused": [False, False, False, False, False, True, False, False, False, False, False, True, False, False],
            "over": [False, False, False, False, False, False, False, False, False, False, True, False, False, False],
        },
        "bounds": {"chunk": chunk, "slots": 2, "bodies": {
            "w1": json.dumps({"model": MODEL, "messages": [{"role": "user", "content": "ace"}], "max_tokens": 3}),
            "cur": json.dumps({"model": MODEL, "messages": [{"role": "user", "content": "ace"}],
                               "max_tokens": 4, "stream": True}),
            "queued": json.dumps({"model": MODEL, "messages": [{"role": "user", "content": "note"}], "max_tokens": 1}),
        }, "scripts": {}},
        "native": {"chunk": 16, "slots": 2, "ticks": 140,
                   "bodies": {"n1": bodies["native1"], "n2": bodies["native2"], "n3": bodies["native3"]}},
    }
    # scheduler scripts and arrivals
    sched_bodies = {
        "r1": json.dumps({"model": MODEL, "messages": [{"role": "user", "content": "ace"}], "max_tokens": 5}),
        "r2": json.dumps({"model": MODEL, "messages": [{"role": "user", "content": "name"}],
                          "max_tokens": 4, "stream": True}),
        "r3": json.dumps({"model": MODEL, "messages": [{"role": "user", "content": "note"}], "max_tokens": 3}),
        "r4": json.dumps({"model": MODEL, "messages": [{"role": "user", "content": "score"}],
                          "max_tokens": 4, "stream": True}),
    }
    texts = {
        "r1": ["ace", "eot"],
        "r2": ["name", "eot"],
        "r3": ["note", "eot"],
        "r4": ["score", "eot"],
    }
    scripts = {}
    for key, text_list in texts.items():
        ids = []
        for item in text_list:
            if item == "eot":
                ids.append(eot)
            else:
                ids.extend(tok.encode(item))
        n = prompt_len(sched_bodies[key])
        scripts[key] = build_script(tok, n, 2, ids)
    arrivals = [
        {"tick": 0, "id": "r1", "body": sched_bodies["r1"]},
        {"tick": 0, "id": "r2", "body": sched_bodies["r2"]},
        {"tick": 2, "id": "r3", "body": sched_bodies["r3"]},
        {"tick": 3, "id": "r4", "body": sched_bodies["r4"]},
        {"tick": 5, "id": "r1", "body": sched_bodies["r1"]},
    ]
    fake["scheduler"]["scripts"] = scripts
    fake["scheduler"]["arrivals"] = arrivals
    fake["scheduler"]["bodies"] = sched_bodies
    bounds_bodies = fake["bounds"]["bodies"]
    bounds_scripts = {
        "w1": build_script(tok, prompt_len(bounds_bodies["w1"]), chunk, [1, 2, 3, 4]),
        "cur": build_script(tok, prompt_len(bounds_bodies["cur"]), chunk, [1, 2, 3, 4, 5]),
        "q0": build_script(tok, prompt_len(bounds_bodies["queued"]), chunk, [2, 3]),
        "f1": build_script(tok, prompt_len(bounds_bodies["cur"]), chunk, [1, 2, 3, 4, 5]),
        "f2": build_script(tok, prompt_len(bounds_bodies["cur"]), chunk, [1, 2, 3, 4, 5]),
    }
    fake["bounds"]["scripts"] = bounds_scripts
    (directory / "fake.json").write_text(json.dumps(fake) + "\n")


# --------------------------------------------------------------------------
# Checks


def normalize_frame(frame: str, is_stream: bool):
    if is_stream:
        if frame == "data: [DONE]\n\n":
            return ["done"]
        if not (frame.startswith("data: ") and frame.endswith("\n\n")):
            return ["bad", frame]
        try:
            return ["json", json.loads(frame[6:-2])]
        except Exception:
            return ["bad", frame]
    try:
        return ["json", json.loads(frame)]
    except Exception:
        return ["bad", frame]


def norm_events(events) -> list:
    out = []
    for event in events:
        is_stream = bool(event["stream"])
        sig = normalize_frame(event["frame"], is_stream)
        out.append([event["id"], is_stream, bool(event["final"]), sig])
    return out


def expected_norm_events(outbox: list) -> list:
    for event in outbox:
        sig = normalize_frame(event["frame"], bool(event["stream"]))
        if sig[0] == "bad":
            raise AssertionError(f"oracle produced a malformed frame: {event['frame']!r}")
    return norm_events(outbox)


def assert_no_closed_in_queues(srv: PyServer, where: str) -> None:
    for qname, queue in (("waiting", srv.admit.waiting), ("prefilling", srv.admit.prefilling),
                         ("running", srv.admit.running)):
        for id in queue:
            slot = srv.requests.get(id)
            if slot is None or slot["closed"]:
                raise AssertionError(f"{where}: closed/unknown request {id} left in {qname}")


def active_rows(srv: PyServer) -> list[dict]:
    rows = []
    for id in sorted(srv.requests):
        slot = srv.requests[id]
        if slot["closed"]:
            phase = "closed"
        elif id in srv.admit.prefilling:
            phase = "prefilling"
        elif id in srv.admit.running:
            phase = "running"
        elif id in srv.admit.waiting:
            phase = "waiting"
        else:
            phase = "other"
        rows.append({"id": id, "phase": phase, "tokens": len(slot["gen"]["tokens"]),
                     "finish": slot["finish_reason"]})
    return rows


def counters(srv: PyServer) -> dict:
    return {"completed": srv.completed, "aborted": srv.aborted, "failed": srv.failed,
            "generated": srv.generated}


class Report:
    def __init__(self) -> None:
        self.failures: dict[str, int] = {}
        self.checked: dict[str, int] = {}

    def check(self, group: str, key: str, actual, expected) -> None:
        self.checked[group] = self.checked.get(group, 0) + 1
        if actual != expected:
            print(f"FAIL {group} {key}: {actual!r} != {expected!r}")
            self.failures[group] = self.failures.get(group, 0) + 1
            return
        if isinstance(actual, list):
            for item in actual:
                if isinstance(item, list) and len(item) == 4 and item[3][0] == "bad":
                    print(f"FAIL {group} {key}: malformed frame {item[3][1]!r}")
                    self.failures[group] = self.failures.get(group, 0) + 1
                    break

    def close(self, group: str, key: str, actual, expected, rel: float, absolute: float) -> None:
        self.checked[group] = self.checked.get(group, 0) + 1
        if not isinstance(actual, list) or len(actual) != len(expected):
            print(f"FAIL {group} {key}: length")
            self.failures[group] = self.failures.get(group, 0) + 1
            return
        for i, (a, e) in enumerate(zip(actual, expected)):
            tol = max(absolute, rel * abs(e))
            if not isinstance(a, (int, float)) or isinstance(a, bool) or abs(a - e) > tol:
                print(f"FAIL {group} {key}[{i}]: {a} != {e} (tol {tol})")
                self.failures[group] = self.failures.get(group, 0) + 1
                return


def load_records(path: Path) -> dict:
    records = {}
    for line in path.read_text().splitlines():
        name, sep, raw = line.partition(" ")
        if sep:
            records[name] = json.loads(raw)
    return records


def make_fake_server(fixture: dict, section: dict, bodies_key: str, scripts_key: str) -> PyServer:
    tok = full_tok()
    srv = PyServer(tok, "fake", "cpu", MINI_S, section["chunk"], section["slots"],
                   fake_logits=section[scripts_key])
    return srv


def run_single(srv: PyServer, id: str, body: str) -> tuple[list, list[int], str]:
    code = srv.submit(id, body)
    assert code is None, code
    events = []
    for _ in range(250):
        if srv.requests[id]["closed"]:
            break
        srv.tick(False, False)
        events.extend(e for e in srv.take() if e["id"] == id)
        if srv.requests[id]["closed"]:
            break
    assert srv.requests[id]["closed"], f"request {id} did not close"
    return events, srv.requests[id]["gen"]["tokens"], srv.requests[id]["finish_reason"]


def run_admission(records: dict, rep: Report, directory: Path) -> None:
    group = "4/synthetic/admission"
    rep.check(group, "start_zero", records.get("admission.start_zero"), "slots")
    traces = admission_trace()
    outputs = [admission_rows(trace) for trace in traces]
    admission_asserts(traces, outputs)
    for trace, expected in zip(traces, outputs):
        name = trace["name"]
        rep.check(group, f"{trace['name']}.rows", records.get(f"admission.{name}.rows"), expected)


def run_request(records: dict, rep: Report, directory: Path) -> None:
    group = "4/synthetic/request"
    tok = full_tok()
    for case in parse_cases():
        name = case["name"]
        status, value = parse_chat_request(case["body"])
        if status == "error":
            rep.check(group, f"{name}.error", records.get(f"request.{name}.error"), value)
            continue
        parsed = records.get(f"request.{name}.parsed")
        expected = {
            "model": value["model"], "stream": value["stream"], "max_tokens": value["max_tokens"],
            "temperature": value["temperature"], "top_p": value["top_p"], "top_k": value["top_k"],
            "seed": value["seed"], "stop": value["stop"], "reasoning_effort": value["reasoning_effort"],
            "preserve_thinking": value["preserve_thinking"], "enable_thinking": value["enable_thinking"],
            "tools_len": len(value["tools"]), "messages_len": len(value["messages"]),
        }
        rep.check(group, f"{name}.parsed", parsed, expected)
        pstatus, prompt = request_prompt(tok, value)
        if pstatus == "error":
            rep.check(group, f"{name}.prompt_error", records.get(f"request.{name}.prompt_error"), prompt)
        else:
            rep.check(group, f"{name}.prompt", records.get(f"request.{name}.prompt"), prompt)
    bodies = json.loads((directory / "bodies.json").read_text())
    submit_expect = {"wrong-model": "request-model", "bad-role": "template-role", "bad-char": "tokenizer-char"}
    for name, code in submit_expect.items():
        rep.check(group, f"submit.{name}", records.get(f"request.submit.{name}"), code)


def run_bounds(records: dict, rep: Report, directory: Path) -> None:
    group = "4/synthetic/bounds"
    fake = json.loads((directory / "fake.json").read_text())
    bodies = fake["bodies"]
    bounds = fake["bounds"]
    tok = full_tok()
    srv = PyServer(tok, "fake", "cpu", MINI_S, bounds["chunk"], bounds["slots"],
                   fake_logits=bounds["scripts"])
    rep.check(group, "exists", records.get("bounds.exists"),
              (srv.submit("w1", bounds["bodies"]["w1"]), srv.submit("w1", bounds["bodies"]["w1"]))[1])
    rep.check(group, "model", records.get("bounds.model"),
              srv.submit("wm", bodies["wrong-model"]))
    rep.check(group, "invalid", records.get("bounds.invalid"), srv.submit("bad", "{not json"))
    rep.check(group, "template", records.get("bounds.template"), srv.submit("badr", bodies["bad-role"]))
    rep.check(group, "char", records.get("bounds.char"), srv.submit("badc", bodies["bad-char"]))
    assert srv.submit("w2", bounds["bodies"]["queued"]) is None
    for i in range(30):
        assert srv.submit(f"q{i}", bounds["bodies"]["queued"]) is None
    rep.check(group, "queue_full", records.get("bounds.queue_full"),
              srv.submit("overflow", bounds["bodies"]["queued"]))
    srv.cancel("w2")
    srv.tick(False, False)
    events = srv.take()
    rep.check(group, "cancel_waiting.events", norm_events(records.get("bounds.cancel_waiting.events")),
              expected_norm_events(events))
    rep.check(group, "cancel_waiting.waiting_len", records.get("bounds.cancel_waiting.waiting_len"),
              len(srv.admit.waiting))
    rep.check(group, "cancel_waiting.counters", records.get("bounds.cancel_waiting.counters"), counters(srv))
    assert_no_closed_in_queues(srv, "bounds cancel_waiting")
    srv.cancel("w1")
    srv.tick(False, False)
    events = srv.take()
    assert_no_closed_in_queues(srv, "bounds cancel_running")
    rep.check(group, "cancel_running.events", norm_events(records.get("bounds.cancel_running.events")),
              expected_norm_events(events))
    rep.check(group, "cancel_running.counters", records.get("bounds.cancel_running.counters"), counters(srv))
    rep.check(group, "cancel_running.finish", records.get("bounds.cancel_running.finish"),
              srv.requests["w1"]["finish_reason"])
    rep.check(group, "cancel_running.queues", records.get("bounds.cancel_running.queues"),
              [len(srv.admit.waiting), len(srv.admit.prefilling), len(srv.admit.running)])
    for tick in range(3):
        srv.tick(False, False)
        events = srv.take()
        assert_no_closed_in_queues(srv, f"bounds drain {tick}")
        rep.check(group, f"drain.{tick}.queues", records.get(f"bounds.drain.{tick}.queues"),
                  [len(srv.admit.waiting), len(srv.admit.prefilling), len(srv.admit.running)])
        rep.check(group, f"drain.{tick}.events", norm_events(records.get(f"bounds.drain.{tick}.events")),
                  expected_norm_events(events))
    # fail_all scenario
    srv2 = PyServer(tok, "fake", "cpu", MINI_S, bounds["chunk"], bounds["slots"],
                    fake_logits=bounds["scripts"])
    assert srv2.submit("f1", bounds["bodies"]["cur"]) is None
    assert srv2.submit("f2", bounds["bodies"]["cur"]) is None
    assert srv2.submit("f3", bounds["bodies"]["queued"]) is None
    srv2.tick(False, False)
    srv2.take()
    assert_no_closed_in_queues(srv2, "bounds fail setup")
    srv2.fail_all()
    assert_no_closed_in_queues(srv2, "bounds fail")
    rep.check(group, "fail.events", norm_events(records.get("bounds.fail.events")),
              expected_norm_events(srv2.take()))
    rep.check(group, "fail.counters", records.get("bounds.fail.counters"), counters(srv2))
    rep.check(group, "fail.queues", records.get("bounds.fail.queues"),
              [len(srv2.admit.waiting), len(srv2.admit.prefilling), len(srv2.admit.running)])


def run_scheduler(records: dict, rep: Report, directory: Path) -> None:
    group = "4/synthetic/scheduler"
    fake = json.loads((directory / "fake.json").read_text())
    sched = fake["scheduler"]
    tok = full_tok()
    srv = PyServer(tok, "fake", "cpu", MINI_S, sched["chunk"], sched["slots"],
                   fake_logits=sched["scripts"])
    arrivals = sched["arrivals"]
    for i in range(sched["ticks"]):
        results = []
        for arrival in arrivals:
            if arrival["tick"] == i:
                code = srv.submit(arrival["id"], arrival["body"])
                results.append({"id": arrival["id"], "code": "ok" if code is None else code})
        srv.tick(sched["paused"][i], sched["over"][i])
        assert_no_closed_in_queues(srv, f"scheduler tick {i}")
        events = srv.take()
        rep.check(group, f"tick.{i}.arrivals", records.get(f"scheduler.tick.{i}.arrivals"), results)
        rep.check(group, f"tick.{i}.active", records.get(f"scheduler.tick.{i}.active"), active_rows(srv))
        rep.check(group, f"tick.{i}.events", norm_events(records.get(f"scheduler.tick.{i}.events")),
                  expected_norm_events(events))
        rep.check(group, f"tick.{i}.counters", records.get(f"scheduler.tick.{i}.counters"), counters(srv))
    finishes = {}
    for id in sched["bodies"]:
        if id in srv.requests:
            finishes[id] = srv.requests[id]["finish_reason"]
    if finishes.get("r1") != "stop" or "r2" in finishes and finishes["r2"] != "stop":
        raise AssertionError(f"scheduler fixtures did not reach stop-token: {finishes}")
    if not any(v == "length" for v in finishes.values()):
        raise AssertionError(f"scheduler fixtures never reached max_tokens length: {finishes}")
    if any(v in ("", "server-error") for v in finishes.values()):
        raise AssertionError(f"scheduler fixture left unfinished or failed: {finishes}")
    rep.check(group, "finishes", records.get("scheduler.finishes"), finishes)


def run_streaming(records: dict, rep: Report, directory: Path) -> None:
    group = "4/synthetic/streaming"
    fake = json.loads((directory / "fake.json").read_text())
    section = fake["streaming"]
    tok = full_tok()
    for key in ["s1", "s2", "s3", "s4", "s5", "s6", "s7"]:
        srv = PyServer(tok, "fake", "cpu", MINI_S, section["chunk"], section["slots"],
                       fake_logits=section["scripts"])
        events, tokens, finish = run_single(srv, key, section["bodies"][key])
        rep.check(group, f"{key}.events", norm_events(records.get(f"streaming.{key}.events")),
                  expected_norm_events(events))
        rep.check(group, f"{key}.tokens", records.get(f"streaming.{key}.tokens"), tokens)
        rep.check(group, f"{key}.finish", records.get(f"streaming.{key}.finish"), finish)
    if records.get("streaming.s1.finish") != "stop":
        raise AssertionError("streaming fixture s1 did not finish with stop")


def run_tools(records: dict, rep: Report, directory: Path) -> None:
    group = "4/synthetic/tools"
    fake = json.loads((directory / "fake.json").read_text())
    section = fake["tools"]
    tok = full_tok()
    for key in ["t1", "t2", "t3", "t4", "t5"]:
        srv = PyServer(tok, "fake", "cpu", MINI_S, section["chunk"], section["slots"],
                       fake_logits=section["scripts"])
        events, tokens, finish = run_single(srv, key, section["bodies"][key])
        rep.check(group, f"{key}.events", norm_events(records.get(f"tools.{key}.events")),
                  expected_norm_events(events))
        rep.check(group, f"{key}.tokens", records.get(f"tools.{key}.tokens"), tokens)
        rep.check(group, f"{key}.finish", records.get(f"tools.{key}.finish"), finish)
    for key in ["t1", "t2", "t3", "t4", "t5"]:
        if records.get(f"tools.{key}.finish") != "tool_calls":
            raise AssertionError(f"tools fixture {key} did not finish with tool_calls")


def validate_completion(doc: dict) -> None:
    if doc.get("object") != "chat.completion" or not isinstance(doc.get("id"), str):
        raise AssertionError(f"bad completion header: {doc}")
    if doc.get("model") != MODEL:
        raise AssertionError("bad completion model")
    choices = doc.get("choices")
    if not isinstance(choices, list) or len(choices) != 1:
        raise AssertionError("bad completion choices")
    choice = choices[0]
    message = choice.get("message")
    if not isinstance(message, dict) or message.get("role") != "assistant" or not isinstance(message.get("content"), str):
        raise AssertionError("bad completion message")
    if choice.get("finish_reason") not in ("stop", "length", "tool_calls"):
        raise AssertionError("bad completion finish_reason")
    usage = doc.get("usage")
    if not isinstance(usage, dict) or set(usage) != {"prompt_tokens", "completion_tokens", "total_tokens"}:
        raise AssertionError("bad completion usage")
    if usage["total_tokens"] != usage["prompt_tokens"] + usage["completion_tokens"]:
        raise AssertionError("bad completion usage total")


def validate_stream(events: list) -> None:
    if not events:
        raise AssertionError("empty stream")
    if events[-1][3] != ["done"]:
        raise AssertionError("stream does not end with [DONE]")
    for event in events:
        if not event[1]:
            raise AssertionError("stream event is not marked stream")
        if event[3][0] == "json":
            obj = event[3][1]
            if obj.get("object") != "chat.completion.chunk" or obj.get("model") != MODEL:
                raise AssertionError(f"bad chunk header: {obj}")
            if not isinstance(obj.get("id"), str) or not obj["id"].startswith("chatcmpl-"):
                raise AssertionError("bad chunk id")
            choices = obj.get("choices")
            if not isinstance(choices, list) or len(choices) != 1:
                raise AssertionError("bad chunk choices")
            if choices[0].get("index") != 0 or not isinstance(choices[0].get("delta"), dict):
                raise AssertionError("bad chunk delta")


def run_fx(records: dict, rep: Report, directory: Path) -> None:
    group = "4/synthetic/fx-contract"
    fake = json.loads((directory / "fake.json").read_text())
    section = fake["fx"]
    tok = full_tok()
    status, value = parse_chat_request(section["bodies"]["fx"])
    assert status == "ok", value
    options = {"tools": value["tools"], "enable_thinking": value["enable_thinking"],
               "reasoning_effort": value["reasoning_effort"],
               "preserve_thinking": value["preserve_thinking"], "add_generation_prompt": True}
    rstatus, rendered = s3.render_chat(value["messages"], options)
    assert rstatus == "ok"
    rep.check(group, "rendered", records.get("fx.rendered"), rendered)
    pstatus, prompt = request_prompt(tok, value)
    rep.check(group, "tokens", records.get("fx.tokens"), prompt)
    rep.check(group, "error_doc", json.loads(records.get("fx.error_doc")),
              {"error": {"message": "request-model", "type": "invalid_request_error"}})
    for key, body_key, validator in [("stream", "fx", validate_stream), ("doc", "fx-doc", None)]:
        srv = PyServer(tok, "fake", "cpu", MINI_S, section["chunk"], section["slots"],
                       fake_logits=section["scripts"])
        events, tokens, finish = run_single(srv, body_key, section["bodies"][body_key])
        rep.check(group, f"{key}.events", norm_events(records.get(f"fx.{key}.events")),
                  expected_norm_events(events))
        rep.check(group, f"{key}.tokens", records.get(f"fx.{key}.tokens"), tokens)
        rep.check(group, f"fx.{key}.finish", records.get(f"fx.{key}.finish"), finish)
        candidate = norm_events(records.get(f"fx.{key}.events"))
        if key == "stream":
            validate_stream(candidate)
            finals = [e[3][1] for e in candidate if e[3][0] == "json" and e[3][1]["choices"][0]["finish_reason"]]
            if len(finals) != 1 or finals[0]["choices"][0]["finish_reason"] != "stop":
                raise AssertionError(f"fx stream missing stop final: {finals}")
            if finals[0]["usage"]["completion_tokens"] != len(tokens):
                raise AssertionError(f"fx stream usage mismatch: {finals[0]['usage']} vs {len(tokens)}")
        else:
            if len(candidate) != 1 or candidate[0][3][0] != "json":
                raise AssertionError(f"expected one completion doc: {candidate}")
            validate_completion(candidate[0][3][1])
            rep.check(group, "doc.finish", candidate[0][3][1]["choices"][0]["finish_reason"], "stop")
            if candidate[0][3][1]["usage"]["completion_tokens"] != len(tokens):
                raise AssertionError("fx doc usage completion_tokens mismatch")


def native_simulation(section: dict, dev: str):
    tok = full_tok()
    srv = PyServer(tok, "native", dev, MINI_S, section["chunk"], section["slots"], fake_logits={})
    codes = {}
    for key in ["n1", "n2", "n3"]:
        codes[key] = srv.submit(key, section["bodies"][key])
    assert all(code is None for code in codes.values()), codes
    events_by_id = {key: [] for key in codes}
    for _ in range(section["ticks"]):
        if all(srv.requests[key]["closed"] for key in codes):
            break
        srv.tick(False, False)
        for event in srv.take():
            if event["id"] in events_by_id:
                events_by_id[event["id"]].append(event)
    for key in codes:
        assert srv.requests[key]["closed"], f"native request {key} did not close"
    return srv, events_by_id


def reference_rows_along(prompt: list[int], tokens: list[int]) -> list[list[float]]:
    model = s3.ReferenceModel(MINI_S, seed=SEED4)
    cache = model.cache()
    row = None
    for token in prompt:
        row = model.step(token, cache)
    rows = [row]
    for token in tokens:
        rows.append(model.step(token, cache))
    return rows


def greedy_margins(prompt: list[int], steps: int) -> list[float]:
    model = s3.ReferenceModel(MINI_S, seed=SEED4)
    cache = model.cache()
    row = None
    for token in prompt:
        row = model.step(token, cache)
    margins = []
    for _ in range(steps):
        top = sorted(row, reverse=True)
        margins.append(top[0] - top[1])
        pick = row.index(top[0])
        row = model.step(pick, cache)
    return margins


def run_native(records: dict, rep: Report, directory: Path, group: str, dev: str) -> None:
    fake = json.loads((directory / "fake.json").read_text())
    section = fake["native"]
    tok = full_tok()
    if dev == "cpu":
        srv, events_by_id = native_simulation(section, "cpu")
        for key in ["n1", "n2", "n3"]:
            slot = srv.requests[key]
            rep.check(group, f"{key}.events", norm_events(records.get(f"native.{key}.events")),
                      expected_norm_events(events_by_id[key]))
            rep.check(group, f"{key}.tokens", records.get(f"native.{key}.tokens"), slot["gen"]["tokens"])
            rep.check(group, f"{key}.finish", records.get(f"native.{key}.finish"), slot["finish_reason"])
        rep.check(group, "counters", records.get("native.counters"), counters(srv))
        for key in ["n1", "n2", "n3"]:
            events = norm_events(records.get(f"native.{key}.events"))
            if key == "n2":
                validate_stream(events)
            else:
                if len(events) != 1 or events[0][3][0] != "json":
                    raise AssertionError(f"expected one native completion doc for {key}: {events}")
                validate_completion(events[0][3][1])
        expected_finishes = {"n1": "length", "n2": "length", "n3": "length"}
        got = {key: srv.requests[key]["finish_reason"] for key in expected_finishes}
        if got != expected_finishes:
            raise AssertionError(f"native fixtures changed shape: {got}")
        for key in ("n1", "n2"):
            status, req = parse_chat_request(section["bodies"][key])
            assert status == "ok"
            pstatus, prompt = request_prompt(tok, req)
            assert pstatus == "ok"
            margins = greedy_margins(prompt, req["max_tokens"])
            if min(margins) <= 2 * 2e-5:
                raise AssertionError(f"{key} greedy margin {min(margins)} is within the CPU tolerance")
        rep.check(group, "finishes", records.get("native.finishes"), got)
        return
    # GPU: tolerance-consistent check: per-step candidate logits match ReferenceModel
    # stepped along the candidate's own token sequence within the Metal tolerance,
    # and the candidate tokens are the deterministic sampler output of those logits.
    rel, absolute = 2e-2, 5e-2
    for key in ["n1", "n2", "n3"]:
        status, req = parse_chat_request(section["bodies"][key])
        assert status == "ok"
        pstatus, prompt = request_prompt(tok, req)
        assert pstatus == "ok"
        tokens = records.get(f"metal.{key}.tokens")
        finish = records.get(f"metal.{key}.finish")
        rows = records.get(f"metal.{key}.step_logits")
        if not isinstance(tokens, list) or not isinstance(rows, list):
            rep.check(group, f"{key}.shape", "bad", "tokens and step_logits lists")
            continue
        if len(rows) != len(tokens) + 1:
            rep.check(group, f"{key}.row_count", len(rows), len(tokens) + 1)
            continue
        if finish == "length" and len(tokens) != req["max_tokens"]:
            rep.check(group, f"{key}.length", len(tokens), req["max_tokens"])
        ref_rows = reference_rows_along(prompt, tokens)
        for i in range(len(tokens) + 1):
            rep.close(group, f"{key}.row.{i}", rows[i], ref_rows[i], rel, absolute)
        state = req["seed"]
        for i, token in enumerate(tokens):
            picked, state = s3.sample(rows[i], req["temperature"], req["top_k"], req["top_p"], state)
            rep.check(group, f"{key}.sample.{i}", token, picked)
        final_tok, _ = s3.sample(rows[len(tokens)], req["temperature"], req["top_k"], req["top_p"], state)
        eos = [tok.special["<|eot|>"], tok.special["<|end_of_text|>"]]
        if finish == "stop":
            if final_tok not in eos:
                rep.check(group, f"{key}.stop", final_tok, "eos")
        elif finish == "length":
            if len(tokens) != req["max_tokens"]:
                rep.check(group, f"{key}.finish", finish, "length at max_tokens")
        else:
            rep.check(group, f"{key}.finish", finish, "stop or length")
        events = norm_events(records.get(f"metal.{key}.events"))
        if key == "n2":
            validate_stream(events)
        else:
            if len(events) != 1 or events[0][3][0] != "json":
                raise AssertionError(f"expected one native completion doc for {key}: {events}")
            validate_completion(events[0][3][1])


def check_cpu(records: dict, directory: Path) -> int:
    rep = Report()
    groups = [
        ("4/synthetic/request", lambda: run_request(records, rep, directory)),
        ("4/synthetic/think-utf8", lambda: run_think_utf8(records, rep)),
        ("4/synthetic/admission", lambda: run_admission(records, rep, directory)),
        ("4/synthetic/bounds", lambda: run_bounds(records, rep, directory)),
        ("4/synthetic/scheduler", lambda: run_scheduler(records, rep, directory)),
        ("4/synthetic/streaming", lambda: run_streaming(records, rep, directory)),
        ("4/synthetic/tools", lambda: run_tools(records, rep, directory)),
        ("4/synthetic/fx-contract", lambda: run_fx(records, rep, directory)),
        ("4/synthetic/native-loop", lambda: run_native(records, rep, directory, "4/synthetic/native-loop", "cpu")),
    ]
    names = []
    for name, fn in groups:
        names.append(name)
        try:
            fn()
        except Exception as exc:
            print(f"FAIL {name}: oracle error: {exc!r}")
            rep.failures[name] = rep.failures.get(name, 0) + 1
    return finish(rep, names)


def run_think_utf8(records: dict, rep: Report) -> None:
    """Think-splitter UTF-8 identity: multi-byte text split across deltas."""
    group = "4/synthetic/think-utf8"
    chunks = ["to=user reasoning h\u00e9llo \u2014 ", "\u4e16\u754c done", " more \u00e9<thi",
              "nk>inside \u2014 \u4e16", "</think>after \u00e9"]
    state = {"open": False, "pending": ""}
    for i, chunk in enumerate(chunks):
        state, deltas = think_feed(state, chunk)
        want = [{"kind": kind, "text": text} for kind, text in deltas]
        rep.check(group, f"{i}.deltas", records.get(f"thinkutf8.{i}.deltas"), want)
    rep.check(group, "pending", records.get("thinkutf8.pending"), state["pending"])
    raw = "<|start|>é to=bash<|message|><atem:invoke name=\"bash\"><atem:parameter name=\"command\">ls</atem:parameter></atem:invoke>"
    rep.check(group, "invokes", records.get("thinkutf8.invokes"),
              extract_tool_calls(raw, "req", []))


def run_multi_turn(records: dict, rep: Report, directory: Path, group: str, dev: str) -> None:
    """Multi-turn GPU identity: turn 1 generates a reply on the GPU stream; turn 2 sends the
    conversation with that reply as the assistant turn, checked against the reference along the
    candidate's own token sequence within the Metal tolerance."""
    fake = json.loads((directory / "fake.json").read_text())
    section = fake["native"]
    tok = full_tok()
    rel, absolute = 2e-2, 5e-2

    def check_turn(name: str, prompt: list[int], req: dict) -> str | None:
        tokens = records.get(f"multi.{name}.tokens")
        rows = records.get(f"multi.{name}.step_logits")
        finish = records.get(f"multi.{name}.finish")
        if not isinstance(tokens, list) or not isinstance(rows, list):
            rep.check(group, f"{name}.shape", "bad", "tokens and step_logits lists")
            return None
        if len(rows) != len(tokens) + 1:
            rep.check(group, f"{name}.row_count", len(rows), len(tokens) + 1)
            return None
        if finish == "length" and len(tokens) != req["max_tokens"]:
            rep.check(group, f"{name}.length", len(tokens), req["max_tokens"])
        if finish not in ("length", "stop"):
            rep.check(group, f"{name}.finish", finish, "length or stop")
        ref_rows = reference_rows_along(prompt, tokens)
        for i in range(len(tokens) + 1):
            rep.close(group, f"{name}.row.{i}", rows[i], ref_rows[i], rel, absolute)
        for i, token in enumerate(tokens):
            top = sorted(range(len(rows[i])), key=lambda k: (-rows[i][k], k))[0]
            rep.check(group, f"{name}.pick.{i}", token, top)
        text = records.get(f"multi.{name}.text")
        if text is not None:
            rep.check(group, f"{name}.text", text, tok.decode(tokens))
        return tok.decode(tokens)

    status, req1 = parse_chat_request(section["bodies"]["n1"])
    assert status == "ok", req1
    pstatus, prompt1 = request_prompt(tok, req1)
    assert pstatus == "ok", prompt1
    reply = check_turn("turn1", prompt1, req1)

    turn2 = {
        "model": MODEL,
        "messages": [
            {"role": "user", "content": "Hello."},
            {"role": "assistant", "content": reply if isinstance(reply, str) else ""},
            {"role": "user", "content": "again"},
        ],
        "stream": False,
        "max_tokens": 5,
        "temperature": 0.0,
    }
    status2, req2 = parse_chat_request(json.dumps(turn2))
    assert status2 == "ok", req2
    pstatus2, prompt2 = request_prompt(tok, req2)
    assert pstatus2 == "ok", prompt2
    rep.check(group, "turn2.prompt", records.get("multi.turn2.prompt"), prompt2)
    content = check_turn("turn2", prompt2, req2)
    events = norm_events(records.get("multi.turn2.events") or [])
    if len(events) != 1 or events[0][3][0] != "json":
        rep.check(group, "turn2.events", events, "one completion doc")
        return
    doc = events[0][3][1]
    validate_completion(doc)
    if isinstance(content, str):
        reasoning, text = split_text(content)
        message = doc["choices"][0]["message"]
        rep.check(group, "turn2.doc.content", message.get("content"), text)
        rep.check(group, "turn2.doc.reasoning", message.get("reasoning_content"), reasoning if reasoning else None)
        rep.check(group, "turn2.doc.finish", doc["choices"][0]["finish_reason"],
                  records.get("multi.turn2.finish"))
        rep.check(group, "turn2.doc.id", doc.get("id"), "chatcmpl-mt2")


def check_gpu(records: dict, directory: Path) -> int:
    rep = Report()
    groups = ["4/metal/native-loop", "4/metal/multi-turn"]
    for group, run in [
        ("4/metal/native-loop", lambda g: run_native(records, rep, directory, g, "gpu")),
        ("4/metal/multi-turn", lambda g: run_multi_turn(records, rep, directory, g, "gpu")),
    ]:
        try:
            run(group)
        except Exception as exc:
            print(f"FAIL {group}: oracle error: {exc!r}")
            rep.failures[group] = rep.failures.get(group, 0) + 1
    return finish(rep, groups)


def finish(rep: Report, groups: list[str]) -> int:
    failed = 0
    for group in groups:
        if rep.failures.get(group, 0):
            print(f"{group} FAILED ({rep.failures[group]} checks)")
            failed += 1
        else:
            print(f"{group} passed")
    if failed:
        print("oracle: FAILURES")
        return 1
    print("oracle: all groups passed")
    return 0


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "prepare":
        prepare(Path(sys.argv[2]))
        return 0
    if len(sys.argv) == 4 and sys.argv[1] == "check":
        records = load_records(Path(sys.argv[2]))
        dev = sys.argv[3]
        if dev == "cpu":
            return check_cpu(records, Path(sys.argv[2]).parent)
        return check_gpu(records, Path(sys.argv[2]).parent)
    print("usage: stage4_oracle.py prepare DIR | check ACTUAL cpu|gpu", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
