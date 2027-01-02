"""XINF-3 oracle: fixtures and independent checks for stateful generation.

Tooling only: never executed by the candidate. Generates synthetic tokenizer,
template, channel, sampling, grammar, stop and generation fixtures; compares
the candidate transcript against an independent Python implementation built on
the scalar Glimmer reference and the tokenizer oracle.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "xinfer" / "reference"))
import glimmer as ref  # noqa: E402
import tokenizer as toklib  # noqa: E402

SEED = b"LAB-2-XINF-2"
MASK64 = (1 << 64) - 1
EOS_EOT = 46
EOS_END = 47

MARKERS = ["<|start|>", "<|message|>", "<|eom|>", "<|eot|>", "<|end_of_text|>"]
HEAD_FLUSH_LIMIT = 96


def gen_tokenizer() -> toklib.Tokenizer:
    return toklib.Tokenizer(toklib.gen_fixture())


def full_tokenizer() -> toklib.Tokenizer:
    return toklib.Tokenizer(toklib.full_fixture())


# --------------------------------------------------------------------------
# Fixtures


ENCODE_CASES = {
    "gen": [
        "name ace 0123 <|eot|>",
        "let me reason",
        "score: 1.5, ok: false",
        "aa ee tt ss",
        "<|start|>to=self<|message|>ace<|eom|>",
        "",
    ],
    "full": [
        "assistant to=self to=user",
        "Hello world.",
        '<atem:invoke name="bash">',
        "let me reason the quick brown fox",
        "to=bash\nls -la /tmp/reports",
    ],
}

DETOK_CASES = [[34, 0, 1, 2], [0, 34, 8], [46]]

BAD_TOKENIZER_FILES = {
    "json": "bad-tok-json.json",
    "schema": "bad-tok-schema.json",
    "type": "bad-tok-type.json",
    "vocab": "bad-tok-vocab.json",
    "merge": "bad-tok-merge.json",
    "merge-missing": "bad-tok-merge-missing.json",
    "special": "bad-tok-special.json",
    "special-id": "bad-tok-special-id.json",
    "special-vocab": "bad-tok-special-vocab.json",
}

TOOL_BASH = {
    "name": "bash",
    "description": "Run a command.",
    "parameters": '{"command":"string"}',
}

TEMPLATE_CASES = [
    {
        "name": "basic",
        "messages": [
            {"role": "system", "content": "You are a careful assistant."},
            {"role": "user", "content": "Hello."},
            {"role": "assistant", "content": "Hi there.", "reasoning": "Let me think."},
        ],
        "options": {"reasoning_effort": "high"},
    },
    {
        "name": "tools",
        "messages": [
            {"role": "system", "content": "You are a careful assistant."},
            {"role": "user", "content": "List files."},
            {"role": "assistant", "content": "Running ls.", "reasoning": "Need a listing."},
        ],
        "options": {"reasoning_effort": "high", "tools": [TOOL_BASH]},
    },
    {
        "name": "effort-low",
        "messages": [
            {"role": "system", "content": "System prompt."},
            {"role": "user", "content": "Question."},
        ],
        "options": {"reasoning_effort": "low"},
    },
    {
        "name": "no-thinking",
        "messages": [
            {"role": "system", "content": "System prompt."},
            {"role": "user", "content": "Question."},
            {"role": "assistant", "content": "Answer.", "reasoning": "Hidden."},
        ],
        "options": {"enable_thinking": False},
    },
    {
        "name": "preserve-on",
        "messages": [
            {"role": "user", "content": "First."},
            {"role": "assistant", "content": "One.", "reasoning": "Reason one."},
            {"role": "user", "content": "Second."},
            {"role": "assistant", "content": "Two.", "reasoning": "Reason two."},
        ],
        "options": {"preserve_thinking": True},
    },
    {
        "name": "preserve-off",
        "messages": [
            {"role": "user", "content": "First."},
            {"role": "assistant", "content": "One.", "reasoning": "Reason one."},
            {"role": "user", "content": "Second."},
            {"role": "assistant", "content": "Two.", "reasoning": "Reason two."},
        ],
        "options": {"preserve_thinking": False},
    },
    {
        "name": "tool-exchange",
        "messages": [
            {"role": "system", "content": "Agent."},
            {"role": "user", "content": "List files."},
            {
                "role": "assistant",
                "tool_calls": [{"name": "bash", "arguments": {"command": "ls"}}],
            },
            {"role": "tool", "content": "out.txt"},
            {"role": "assistant", "content": "Done."},
        ],
        "options": {"tools": [TOOL_BASH], "reasoning_effort": "low"},
    },
    {
        "name": "no-prompt",
        "messages": [{"role": "user", "content": "Only user."}],
        "options": {"add_generation_prompt": False},
    },
    {
        "name": "empty-messages",
        "messages": [],
        "options": {"reasoning_effort": "high"},
    },
    {
        "name": "bad-role",
        "messages": [{"role": "bogus", "content": "x"}],
        "options": {},
    },
    {
        "name": "bad-system-order",
        "messages": [
            {"role": "user", "content": "x"},
            {"role": "system", "content": "y"},
        ],
        "options": {},
    },
    {
        "name": "bad-empty-assistant",
        "messages": [{"role": "assistant"}],
        "options": {},
    },
    {
        "name": "bad-empty-user",
        "messages": [{"role": "user"}],
        "options": {},
    },
    {
        "name": "bad-empty-tool",
        "messages": [{"role": "tool"}],
        "options": {},
    },
    {
        "name": "bad-recipient",
        "messages": [{"role": "user", "content": "x", "recipient": "to x"}],
        "options": {},
    },
    {
        "name": "bad-tool-name",
        "messages": [
            {"role": "assistant", "tool_calls": [{"name": "", "arguments": {}}]},
        ],
        "options": {},
    },
    {
        "name": "bad-tool-arg",
        "messages": [
            {"role": "assistant", "tool_calls": [{"name": "bash", "arguments": {"": "x"}}]},
        ],
        "options": {},
    },
    {
        "name": "bad-effort",
        "messages": [{"role": "user", "content": "x"}],
        "options": {"reasoning_effort": "medium"},
    },
]

THINKING_CASES = [
    {
        "name": "basic",
        "chunks": ["to=self", "<|message|>", "let me think", "<|eom|>", "Hello", "<|eot|>"],
    },
    {
        "name": "split-markers",
        "chunks": ["<|sta", "rt|>", "to=user", "<|mes", "sage|>", "hi", "<|eo", "m|>", "ok", "<|eot|>"],
    },
    {
        "name": "header-flush",
        "chunks": ["header ", "a" * 90, "b" * 10, "<|eom|>", "after"],
    },
    {
        "name": "tool-suppress",
        "chunks": [
            "to=bash",
            "<|message|>",
            '<atem:invoke name="bash">ls</atem:invoke>',
            "<|eom|>",
            "to=user",
            "<|message|>",
            "ok",
            "<|eot|>",
        ],
    },
    {
        "name": "unterminated-think",
        "chunks": ["to=self", "<|message|>", "reason only"],
    },
    {
        "name": "head-tail",
        "chunks": ["to=user", " stray"],
    },
    {
        "name": "think-then-user",
        "chunks": ["to=self", "<|message|>", "r1", "<|eom|>", "to=user", "<|message|>", "a1"],
    },
    {
        "name": "start-closes-think",
        "chunks": ["to=self", "<|message|>", "r", "<|start|>", "to=user", "<|message|>", "a"],
    },
    {
        "name": "partial-suffix",
        "chunks": ["to=user<|message|>x", "<|e", "ot|>after"],
    },
    {
        "name": "empty-to-prefix",
        "chunks": [" to= to=self", "<|message|>", "think", "<|eot|>"],
    },
    {
        "name": "utf8-multibyte",
        "chunks": ["to=user", "<|message|>", "h\u00e9llo \u2014 \u4e16\u754c", "<|eom|>", "done"],
    },
]

SAMPLE_LOGITS = [round(math.sin(i * 1.7 + 0.3) * 6.0, 3) for i in range(48)]

SAMPLING_CASES = [
    {"name": "greedy", "temperature": 0.0, "top_k": 0, "top_p": 1.0, "seed": 1, "draws": 5},
    {"name": "temp08", "temperature": 0.8, "top_k": 0, "top_p": 1.0, "seed": 42, "draws": 6},
    {"name": "topk5", "temperature": 0.7, "top_k": 5, "top_p": 1.0, "seed": 7, "draws": 6},
    {"name": "topp09", "temperature": 1.1, "top_k": 0, "top_p": 0.9, "seed": 99, "draws": 6},
    {"name": "tiny", "temperature": 0.05, "top_k": 3, "top_p": 0.6, "seed": 123456789, "draws": 5},
]

GRAMMAR_PREFIXES = [
    "",
    "{",
    '{"name":"ab"',
    '{"name":"ab",',
    '{"name":"ab","score":-1.',
    '{"name":"ab","score":-1.25,"count":12',
    '{"name":"ab","score":-1.25,"count":123,"ok":tr',
    '{"name":"ab","score":-1.25,"count":123,"ok":true,"note":null,"tags":["a"',
    '{"name":"ab","score":-1.25,"count":123,"ok":true,"note":null,"tags":["a","bc"]}',
]

GEN_FIXTURES = {
    "greedy": {"prompt": [3, 1, 4, 1, 5], "max_tokens": 6, "seed": 1},
    "prefill": {"seq": [3, 1, 4, 1, 5, 3, 1], "chunk": 2},
    "decode": {"seq": [3, 1, 4, 1, 5, 3, 1], "prefix": 4},
    "offsets": {"seq": [3, 1, 4, 1, 5, 3, 1]},
    "wraparound": {"seq": [3, 1, 4, 1, 5, 3, 1]},
    "cancel_prefill": {"prompt": [3, 1, 4, 1, 5], "chunk": 2, "cancel_chunk": 1, "max_tokens": 4},
    "cancel_decode": {"prompt": [3, 1, 4, 1, 5], "max_tokens": 4, "cancel_after": 2},
    "cached": {"seq": [3, 1, 4, 1, 5, 3, 1], "prefix": 4},
    "batch": {"lane_a": [3, 1, 4, 1, 5], "lane_b": [2, 8, 1], "steps": 3},
    "grammar": {"prompt": [3, 1, 4, 1], "max_steps": 80, "eos": EOS_EOT},
}


def stops_fixtures() -> list[dict]:
    tok = gen_tokenizer()
    eot, end = EOS_EOT, EOS_END

    def enc(text: str) -> list[int]:
        return tok.encode(text)

    user_prefix = enc("<|start|>to=user<|message|>")
    two_messages = enc("<|start|>to=self<|message|>let<|eom|><|start|>to=user<|message|>ace<|eom|>")
    return [
        {
            "name": "stop-token",
            "prompt": [3, 1, 4],
            "max_tokens": 32,
            "seed": 1,
            "teacher": user_prefix + enc("ace") + [eot, enc("ok")[0]],
            "stop_tokens": [eot, end],
            "stop_strings": [],
            "stop_reasoning": False,
        },
        {
            "name": "stop-string-split",
            "prompt": [3, 1, 4],
            "max_tokens": 32,
            "seed": 1,
            "teacher": user_prefix + enc("name") + enc("ok"),
            "stop_tokens": [eot, end],
            "stop_strings": ["ame"],
            "stop_reasoning": False,
        },
        {
            "name": "stop-string-three",
            "prompt": [3, 1, 4],
            "max_tokens": 32,
            "seed": 1,
            "teacher": user_prefix + enc("name") + enc("ok"),
            "stop_tokens": [eot, end],
            "stop_strings": ["nam"],
            "stop_reasoning": False,
        },
        {
            "name": "stop-string-later",
            "prompt": [3, 1, 4],
            "max_tokens": 32,
            "seed": 1,
            "teacher": user_prefix + enc("ace name") + enc("ok"),
            "stop_tokens": [eot, end],
            "stop_strings": ["me"],
            "stop_reasoning": False,
        },
        {
            "name": "reasoning-stop",
            "prompt": [3, 1, 4],
            "max_tokens": 32,
            "seed": 1,
            "teacher": two_messages + enc("name") + [eot],
            "stop_tokens": [eot, end],
            "stop_strings": [],
            "stop_reasoning": True,
        },
        {
            "name": "reasoning-off",
            "prompt": [3, 1, 4],
            "max_tokens": 32,
            "seed": 1,
            "teacher": two_messages + [eot],
            "stop_tokens": [eot, end],
            "stop_strings": [],
            "stop_reasoning": False,
        },
        {
            "name": "eom-continues",
            "prompt": [3, 1, 4],
            "max_tokens": 32,
            "seed": 1,
            "teacher": enc("<|start|>to=user<|message|>ace<|eom|><|start|>to=user<|message|>name<|eom|>") + [eot],
            "stop_tokens": [eot, end],
            "stop_strings": [],
            "stop_reasoning": False,
        },
        {
            "name": "stop-end-of-text",
            "prompt": [3, 1, 4],
            "max_tokens": 32,
            "seed": 1,
            "teacher": user_prefix + enc("ok") + [end, enc("ace")[0]],
            "stop_tokens": [eot, end],
            "stop_strings": [],
            "stop_reasoning": False,
        },
        {
            "name": "max-token",
            "prompt": [3, 1, 4, 1, 5],
            "max_tokens": 3,
            "seed": 1,
            "teacher": [],
            "stop_tokens": [eot, end],
            "stop_strings": [],
            "stop_reasoning": False,
        },
    ]


STOP_EXPECTATIONS = {
    "stop-token": ("stop-token", "ace"),
    "stop-string-split": ("stop-string", "n"),
    "stop-string-three": ("stop-string", ""),
    "stop-string-later": ("stop-string", "ace na"),
    "reasoning-stop": ("reasoning-stop", "<think>let</think>"),
    "reasoning-off": ("stop-token", "<think>let</think>ace"),
    "eom-continues": ("stop-token", "acename"),
    "stop-end-of-text": ("stop-token", "ok"),
    "max-token": ("max-tokens", None),
}


# --------------------------------------------------------------------------
# Independent oracle implementations


def render_chat(messages: list[dict], options: dict) -> tuple[str, str]:
    tools = options.get("tools") or []
    enable_thinking = options.get("enable_thinking", True)
    effort = options.get("reasoning_effort", "high")
    preserve = options.get("preserve_thinking", False)
    add_prompt = options.get("add_generation_prompt", True)
    if effort not in ("low", "high"):
        return ("error", "template-effort")

    def valid_token(name: str) -> bool:
        return bool(name) and not any(ch in " \n<>|" for ch in name)

    def header(role: str, recipient: str | None) -> str:
        out = "<|start|>" + role
        if recipient:
            out += " to=" + recipient
        return out + "<|message|>"

    def tool_block() -> str:
        out = "<atem:function_definitions>"
        for tool in tools:
            out += '\n<atem:function name="' + tool["name"] + '">' + tool["description"]
            out += "<atem:parameters>" + tool["parameters"] + "</atem:parameters></atem:function>"
        return out + "\n</atem:function_definitions>"

    directive = (
        "\n\n# Reasoning\nEffort: low. Think briefly in the to=self channel."
        if effort == "low"
        else "\n\n# Reasoning\nEffort: high. Think carefully in the to=self channel."
    )
    out = ""
    for index, message in enumerate(messages):
        role = message.get("role", "")
        if "recipient" in message and message["recipient"] is not None:
            if not valid_token(message["recipient"]):
                return ("error", "template-recipient")
        if role == "system":
            if index != 0:
                return ("error", "template-system-order")
            body = message.get("content") or ""
            if tools:
                body += "\n\n" + tool_block()
            if enable_thinking:
                body += directive
            out += header("system", None) + body + "<|eom|>"
        elif role == "user":
            if message.get("content") is None:
                return ("error", "template-empty-user")
            out += header("user", message.get("recipient")) + message["content"] + "<|eom|>"
        elif role == "assistant":
            calls = message.get("tool_calls") or []
            content = message.get("content") or ""
            reasoning = message.get("reasoning") or ""
            if content == "" and reasoning == "" and not calls:
                return ("error", "template-empty-assistant")
            if enable_thinking and reasoning != "" and (preserve or index == len(messages) - 1):
                out += header("assistant", "self") + reasoning + "<|eom|>"
            if content != "":
                out += header("assistant", message.get("recipient")) + content + "<|eom|>"
            for call in calls:
                if not valid_token(call.get("name", "")):
                    return ("error", "template-tool-call")
                block = '<atem:invoke name="' + call["name"] + '">'
                for key, value in call.get("arguments", {}).items():
                    if not valid_token(key):
                        return ("error", "template-tool-call")
                    block += '<atem:parameter name="' + key + '">' + value + "</atem:parameter>"
                block += "</atem:invoke>"
                out += header("assistant", call["name"]) + block + "<|eom|>"
        elif role == "tool":
            if message.get("content") is None:
                return ("error", "template-empty-tool")
            recipient = message.get("recipient") or "assistant"
            out += header("tool", recipient) + message["content"] + "<|eom|>"
        else:
            return ("error", "template-role")
    if add_prompt:
        out += "<|start|>assistant" if enable_thinking else "<|start|>assistant<|message|>"
    return ("ok", out)


class Splitter:
    """Independent Python port of the donor channel splitter."""

    def __init__(self) -> None:
        self.buffer = ""
        self.channel: str | None = None
        self.head = ""
        self.think_open = False
        self.stopped = False

    def _partial_suffix_len(self, text: str) -> int:
        max_len = min(len(text), max(len(m) for m in MARKERS) - 1)
        for size in range(max_len, 0, -1):
            suffix = text[-size:]
            if any(m.startswith(suffix) for m in MARKERS):
                return size
        return 0

    def _emit_body(self, text: str) -> tuple[str, str]:
        if not text:
            return "", ""
        if self.channel in ("text", "thinking"):
            return text, text
        if self.channel == "tool":
            return "", ""
        self.head += text
        if len(self.head) > HEAD_FLUSH_LIMIT:
            head, self.head = self.head, ""
            self.channel = "text"
            return head, head
        return "", ""

    def _close_channel(self) -> tuple[str, str]:
        out = ""
        if self.think_open:
            out = "</think>"
            self.think_open = False
        self.channel = None
        self.head = ""
        return out, out

    def _handle_marker(self, marker: str) -> tuple[str, str]:
        out = ""
        if marker == "<|message|>":
            head, self.head = self.head, ""
            recipient = None
            i = 0
            while i <= len(head) - 3:
                if head[i:i + 3] == "to=" and not (
                        i > 0 and (head[i - 1].isalnum() or head[i - 1] == "_")):
                    end = i + 3
                    while end < len(head) and not head[end].isspace() and head[end] != "<":
                        end += 1
                    if end > i + 3:
                        recipient = head[i + 3:end]
                        break
                i += 1
            if recipient == "self":
                self.channel = "thinking"
                if not self.think_open:
                    out = "<think>"
                    self.think_open = True
            elif recipient is None or recipient == "user":
                if self.think_open:
                    out = "</think>"
                    self.think_open = False
                self.channel = "text"
            else:
                if self.think_open:
                    out = "</think>"
                    self.think_open = False
                self.channel = "tool"
        elif marker == "<|eom|>":
            out, _ = self._close_channel()
        elif marker in ("<|eot|>", "<|end_of_text|>"):
            out, _ = self._close_channel()
            self.stopped = True
        elif marker == "<|start|>":
            out, _ = self._close_channel()
        return out, out

    def feed(self, text: str) -> tuple[str, str]:
        if not text:
            return "", ""
        self.buffer += text
        stream = visible = ""
        while True:
            first_idx = -1
            first_marker = None
            for marker in MARKERS:
                idx = self.buffer.find(marker)
                if idx >= 0 and (first_idx < 0 or idx < first_idx):
                    first_idx = idx
                    first_marker = marker
            if first_marker is None:
                break
            s, v = self._emit_body(self.buffer[:first_idx])
            stream += s
            visible += v
            ms, mv = self._handle_marker(first_marker)
            stream += ms
            visible += mv
            self.buffer = self.buffer[first_idx + len(first_marker):]
        keep = self._partial_suffix_len(self.buffer)
        ready = self.buffer[:len(self.buffer) - keep]
        self.buffer = self.buffer[len(self.buffer) - keep:]
        s, v = self._emit_body(ready)
        return stream + s, visible + v

    def finish(self) -> tuple[str, str]:
        s, v = self._emit_body(self.buffer)
        self.buffer = ""
        head, self.head = self.head, ""
        if head:
            s += head
            v += head
        if self.think_open:
            s += "</think>"
            v += "</think>"
            self.think_open = False
        return s, v


# ---- grammar oracle (independent recursive-descent recognizer) -----------

STR_CHARS = set("abcdefghijklmnopqrstuvwxyz")
KEY_NAMES = {"name": "name", "score": "score", "count": "count", "ok": "ok", "note": "note", "tags": "tags"}


def _bounded_string(text: str, pos: int, min_len: int, max_len: int) -> tuple[bool, int]:
    count = 0
    n = len(text)
    while True:
        if pos == n:
            return True, pos
        ch = text[pos]
        if ch in STR_CHARS:
            if count >= max_len:
                return False, pos
            count += 1
            pos += 1
            continue
        if ch == '"':
            if count < min_len:
                return False, pos
            return True, pos + 1
        return False, pos


def _literal(text: str, pos: int, options: tuple[str, ...]) -> tuple[bool, int]:
    n = len(text)
    for lit in options:
        k = 0
        while k < len(lit) and pos + k < n and text[pos + k] == lit[k]:
            k += 1
        if k == len(lit):
            return True, pos + k
        if pos + k == n:
            return True, pos + k
    return False, pos


def _number(text: str, pos: int, max_int: int, allow_frac: bool) -> tuple[bool, int]:
    n = len(text)
    if pos < n and text[pos] == "-":
        pos += 1
        if pos == n:
            return True, pos
    digits = 0
    while digits < max_int and pos < n and text[pos].isdigit():
        digits += 1
        pos += 1
    if digits == 0:
        if pos == n:
            return True, pos
        return False, pos
    if pos == n:
        return True, pos
    if allow_frac and text[pos] == ".":
        pos += 1
        if pos == n:
            return True, pos
        frac = 0
        while frac < 2 and pos < n and text[pos].isdigit():
            frac += 1
            pos += 1
        if frac == 0:
            if pos == n:
                return True, pos
            return False, pos
        if pos == n:
            return True, pos
    return True, pos


def _tags(text: str, pos: int) -> tuple[bool, int]:
    n = len(text)
    pos += 1
    if pos == n:
        return True, pos
    if text[pos] == "]":
        return True, pos + 1
    if text[pos] != '"':
        return False, pos
    items = 0
    while True:
        ok, pos = _bounded_string(text, pos + 1, 1, 4)
        if not ok:
            return False, pos
        if pos == n:
            return True, pos
        items += 1
        if items >= 2:
            if text[pos] != "]":
                return False, pos
            return True, pos + 1
        ch = text[pos]
        if ch == ",":
            pos += 1
            if pos == n:
                return True, pos
            if text[pos] != '"':
                return False, pos
            continue
        if ch == "]":
            return True, pos + 1
        return False, pos


def _value(text: str, pos: int, key: str) -> tuple[bool, int]:
    n = len(text)
    if key == "name":
        if text[pos] != '"':
            return False, pos
        return _bounded_string(text, pos + 1, 1, 4)
    if key == "tags":
        if text[pos] != "[":
            return False, pos
        return _tags(text, pos)
    if key == "ok":
        return _literal(text, pos, ("true", "false"))
    if key == "note":
        return _literal(text, pos, ("null",))
    if key == "score":
        return _number(text, pos, 2, True)
    return _number(text, pos, 3, False)


def parse_document(text: str) -> tuple[bool, bool]:
    n = len(text)
    if n == 0:
        return True, False
    if text[0] != "{":
        return False, False
    pos = 1
    seen: set[str] = set()
    first = True
    while True:
        if pos == n:
            return True, False
        if text[pos] == "}" and first:
            pos += 1
            if pos != n:
                return False, False
            return len(seen) == 6, True
        first = False
        if text[pos] != '"':
            return False, False
        pos += 1
        key = ""
        while True:
            if pos == n:
                return True, False
            ch = text[pos]
            if ch in STR_CHARS:
                if len(key) >= 6:
                    return False, False
                if not any(name.startswith(key + ch) and name not in seen for name in KEY_NAMES):
                    return False, False
                key += ch
                pos += 1
                continue
            if ch == '"':
                if not key:
                    return False, False
                pos += 1
                break
            return False, False
        if key not in KEY_NAMES or key in seen:
            return False, False
        seen.add(key)
        if pos == n:
            return True, False
        if text[pos] != ":":
            return False, False
        pos += 1
        if pos == n:
            return True, False
        ok, pos = _value(text, pos, key)
        if not ok:
            return False, False
        if pos == n:
            return True, False
        ch = text[pos]
        if ch == ",":
            if len(seen) == 6:
                return False, False
            pos += 1
            continue
        if ch == "}":
            pos += 1
            if pos != n:
                return False, False
            return len(seen) == 6, True
        return False, False


def grammar_allowed(tok: toklib.Tokenizer, prefix: str, eos: int) -> list[int]:
    ok, complete = parse_document(prefix)
    assert ok, prefix
    if complete:
        return [eos]
    allowed = []
    for token_id in sorted(tok.by_id):
        if token_id in tok.special_ids:
            continue
        ok, _ = parse_document(prefix + tok.by_id[token_id])
        if ok:
            allowed.append(token_id)
    return allowed


# ---- incremental scalar reference ----------------------------------------


def _rope_row(cfg: ref.Config, layer: int, row: list[float], pos: int) -> list[float]:
    theta = cfg.thetas[layer]
    if theta == 0:
        return row
    half = cfg.head_dim // 2
    cos, sin = [], []
    for i in range(half):
        freq = theta ** (-2.0 * i / cfg.head_dim)
        angle = pos * freq
        cos.append(math.cos(angle))
        sin.append(math.sin(angle))
    x1, x2 = row[:half], row[half:]
    out = [ref.F32(a * c - b * s) for a, b, c, s in zip(x1, x2, cos, sin)]
    out += [ref.F32(b * c + a * s) for a, b, c, s in zip(x1, x2, cos, sin)]
    return out


class ReferenceModel:
    """Scalar cached single-step reference; mirrors glimmer.py forward math."""

    def __init__(self, cfg: ref.Config, seed: bytes = SEED) -> None:
        self.cfg = cfg
        weights = ref.build_weights(cfg, seed)
        shapes = {name: (rows, cols) for name, rows, cols, _ in ref.weight_shapes(cfg)}
        self.affine: dict[str, tuple[int, int, list[float]]] = {}
        self.norms: dict[str, list[float]] = {}
        for name, value in weights.items():
            if isinstance(value, tuple):
                packed, scales, biases, bits = value
                rows, cols = shapes[name]
                groups = cols // 64
                codes = ref.unpack_codes(packed, bits, rows * cols)
                deq = []
                for r in range(rows):
                    for c in range(cols):
                        i = r * groups + (c // 64)
                        deq.append(ref.F32(codes[i * 64 + (c % 64)] * scales[i] + biases[i]))
                self.affine[name] = (rows, cols, deq)
            else:
                self.norms[name] = value
        ec, es, eb, ebits = weights["embed_tokens"]
        self.embed_codes = ref.unpack_codes(ec, ebits, cfg.vocab * cfg.hidden)
        self.embed_scales = es
        self.embed_biases = eb

    def cache(self) -> dict:
        return {
            "pos": 0,
            "layers": [
                {"k": [[] for _ in range(self.cfg.kv_heads)], "v": [[] for _ in range(self.cfg.kv_heads)]}
                for _ in range(len(self.cfg.layers))
            ],
        }

    def _project(self, x: list[float], name: str) -> list[float]:
        rows, cols, w = self.affine[name]
        out = []
        for r in range(rows):
            base = r * cols
            total = 0.0
            for c in range(cols):
                total += x[c] * w[base + c]
            out.append(ref.F32(total))
        return out

    def _embed_row(self, token: int) -> list[float]:
        cfg = self.cfg
        g = ref.groups(cfg.hidden)
        row = []
        for c in range(cfg.hidden):
            i = token * g + (c // 64)
            row.append(ref.F32(self.embed_codes[i * 64 + (c % 64)] * self.embed_scales[i] + self.embed_biases[i]))
        return row

    def step(self, token: int, cache: dict) -> list[float]:
        cfg = self.cfg
        pos = cache["pos"]
        hidden = ref.rms_norm(self._embed_row(token), cfg.rms_eps)
        for li, kind in enumerate(cfg.layers):
            residual = hidden[:]
            normed = ref.centered_norm(hidden, self.norms[f"layers.{li}.input_layernorm.weight"], cfg.rms_eps)
            q_full = self._project(normed, f"layers.{li}.self_attn.q_proj")
            k_full = self._project(normed, f"layers.{li}.self_attn.k_proj")
            v_full = self._project(normed, f"layers.{li}.self_attn.v_proj")
            gate_full = self._project(normed, f"layers.{li}.self_attn.gate_proj")
            q_heads = []
            for h in range(cfg.heads):
                q = ref.rms_norm(q_full[h * cfg.head_dim:(h + 1) * cfg.head_dim], cfg.rms_eps)
                q = [ref.F32(v * cfg.qk_scale) for v in q]
                q_heads.append(_rope_row(cfg, li, q, pos))
            for h in range(cfg.kv_heads):
                k = ref.rms_norm(k_full[h * cfg.head_dim:(h + 1) * cfg.head_dim], cfg.rms_eps)
                cache["layers"][li]["k"][h].append(_rope_row(cfg, li, k, pos))
                cache["layers"][li]["v"][h].append(v_full[h * cfg.head_dim:(h + 1) * cfg.head_dim])
            window = cfg.window if kind == "sliding" else 0
            start, end = ref.visible(pos, window)
            attn_out = []
            for h in range(cfg.heads):
                kv = h * cfg.kv_heads // cfg.heads
                qv = q_heads[h]
                keys = cache["layers"][li]["k"][kv]
                values = cache["layers"][li]["v"][kv]
                scores = []
                for p in range(start, end):
                    scores.append(ref.F32(sum(a * b for a, b in zip(qv, keys[p])) / math.sqrt(cfg.head_dim)))
                m = max(scores)
                exps = [math.exp(s - m) for s in scores]
                total = sum(exps)
                attn_w = [e / total for e in exps]
                for d in range(cfg.head_dim):
                    attn_out.append(ref.F32(sum(w * values[p][d] for w, p in zip(attn_w, range(start, end)))))
            gated = [ref.F32(c * (1.0 / (1.0 + math.exp(-g)))) for c, g in zip(attn_out, gate_full)]
            attn_proj = self._project(gated, f"layers.{li}.self_attn.o_proj")
            a = ref.centered_norm(attn_proj, self.norms[f"layers.{li}.post_attention_layernorm.weight"], cfg.post_eps)
            hstate = [ref.F32(r + v) for r, v in zip(residual, a)]
            mlp_in = ref.centered_norm(hstate, self.norms[f"layers.{li}.pre_feedforward_layernorm.weight"], cfg.rms_eps)
            up = self._project(mlp_in, f"layers.{li}.mlp.up_proj")
            gate = self._project(mlp_in, f"layers.{li}.mlp.gate_proj")
            swiglu = [ref.F32(ref.silu(gv) * uv) for gv, uv in zip(gate, up)]
            down = self._project(swiglu, f"layers.{li}.mlp.down_proj")
            f = ref.centered_norm(down, self.norms[f"layers.{li}.post_feedforward_layernorm.weight"], cfg.post_eps)
            hidden = [ref.F32(a_ + b_) for a_, b_ in zip(hstate, f)]
        cache["pos"] = pos + 1
        normed_final = ref.rms_norm(hidden, cfg.rms_eps)
        normed_final = [ref.F32(v * w) for v, w in zip(normed_final, self.norms["norm.weight"])]
        logits_pre = self._project(normed_final, "lm_head")
        return [ref.F32(math.tanh(ref.F32((v * cfg.output_multiplier) / cfg.softcap)) * cfg.softcap) for v in logits_pre]


# ---- deterministic sampling oracle ---------------------------------------


def rng_step(state: int) -> int:
    value = state & MASK64
    value ^= (value << 13) & MASK64
    value ^= value >> 7
    value ^= (value << 17) & MASK64
    value &= MASK64
    return value if value < (1 << 63) else value - (1 << 64)


def rng_word_shr(state: int, count: int) -> int:
    return (state & MASK64) >> count


def argmax_index(logits: list[float]) -> int:
    best = 0
    best_value = logits[0]
    for i in range(1, len(logits)):
        if logits[i] > best_value:
            best_value = logits[i]
            best = i
    return best


def sample(logits: list[float], temperature: float, top_k: int, top_p: float, state: int) -> tuple[int, int]:
    if temperature == 0.0:
        return argmax_index(logits), state
    count = len(logits)
    scaled = [v / temperature for v in logits]
    order = sorted(range(count), key=lambda i: (-scaled[i], i))
    if top_k > 0 and top_k < count:
        order = order[:top_k]
    max_value = scaled[order[0]]
    exps = [math.exp(scaled[i] - max_value) for i in order]
    total = sum(exps)
    probs = []
    kept = []
    cumulative = 0.0
    nucleus_done = False
    for j, idx in enumerate(order):
        if nucleus_done:
            break
        p = exps[j] / total
        probs.append(p)
        kept.append(idx)
        cumulative += p
        if top_p < 1.0 and cumulative >= top_p:
            nucleus_done = True
    if top_p >= 1.0 and len(kept) != len(order):
        raise AssertionError("top_p=1.0 must keep every candidate")
    total2 = sum(probs)
    next_state = rng_step(state)
    unit = rng_word_shr(next_state, 11) * (1.0 / 9007199254740992.0)
    acc = 0.0
    chosen = kept[-1]
    for j, p in enumerate(probs):
        acc += p / total2
        if unit < acc:
            chosen = kept[j]
            break
    return chosen, next_state


# ---- generation pipeline oracle ------------------------------------------


def earliest_stop(text: str, stops: list[str]) -> int:
    best = -1
    best_len = 0
    for stop in stops:
        if not stop:
            continue
        idx = text.find(stop)
        if idx < 0:
            continue
        if best < 0 or idx < best or (idx == best and len(stop) > best_len):
            best = idx
            best_len = len(stop)
    return best


def stop_suffix_len(text: str, stops: list[str]) -> int:
    longest = max((len(s) for s in stops), default=0)
    n = len(text)
    max_len = min(longest - 1, n)
    for size in range(max_len, 0, -1):
        suffix = text[n - size:]
        if any(len(s) >= size and s.startswith(suffix) for s in stops):
            return size
    return 0


def greedy_run(model: ReferenceModel, tok: toklib.Tokenizer, prompt: list[int], max_tokens: int,
               stop_tokens: list[int], stop_strings: list[str], stop_reasoning: bool,
               teacher: list[int] | None = None, cancel_after: int = -1,
               temperature: float = 0.0, seed: int = 1, top_k: int = 0, top_p: float = 1.0) -> dict:
    cfg = model.cfg
    cache = model.cache()
    logits = None
    for token in prompt:
        logits = model.step(token, cache)
    tokens: list[int] = []
    state = seed
    detok = toklib.Streaming(tok)
    splitter = Splitter()
    committed = ""
    pending = ""
    reason = ""
    teacher = list(teacher or [])
    teacher_pos = 0
    while True:
        if cancel_after >= 0 and len(tokens) >= cancel_after:
            reason = "cancelled"
            break
        if len(tokens) >= max_tokens:
            reason = "max-tokens"
            break
        if teacher_pos < len(teacher):
            token = teacher[teacher_pos]
            teacher_pos += 1
        else:
            token, state = sample(logits, temperature, top_k, top_p, state)
        if token in stop_tokens:
            reason = "stop-token"
            break
        logits = model.step(token, cache)
        tokens.append(token)
        delta = detok.add(token)
        before_open = splitter.think_open
        stream_delta, visible_delta = splitter.feed(delta)
        pending += visible_delta
        stop_at = earliest_stop(pending, stop_strings)
        if stop_at >= 0:
            committed += pending[:stop_at]
            pending = ""
            reason = "stop-string"
            break
        keep = stop_suffix_len(pending, stop_strings)
        if len(pending) > keep:
            committed += pending[:len(pending) - keep]
            pending = pending[len(pending) - keep:]
        if stop_reasoning and before_open and not splitter.think_open:
            reason = "reasoning-stop"
            break
    if reason not in ("stop-string", "cancelled"):
        s, _ = splitter.finish()
        pending += s
    if reason == "stop-string":
        text = committed
    elif reason == "cancelled":
        text = committed + pending
    else:
        text = committed + pending
        pending = ""
    return {"tokens": tokens, "text": text, "reason": reason, "logits": logits,
            "cache": cache, "offset": cache["pos"], "rng": state}


# --------------------------------------------------------------------------
# Fixture preparation


def prepare(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    gen = toklib.gen_fixture()
    full = toklib.full_fixture()
    toklib.write_fixture(directory, "tok-gen", gen)
    toklib.write_fixture(directory, "tok-full", full)
    toklib.write_bad_fixtures(directory, gen)
    (directory / "tokenizer_cases.json").write_text(json.dumps({
        "encode": ENCODE_CASES,
        "detok": DETOK_CASES,
        "bad": BAD_TOKENIZER_FILES,
        "bad_chars": {"gen": "b", "full": "Ω"},
        "bad_ids": [99, -1],
    }) + "\n")
    (directory / "template.json").write_text(json.dumps(TEMPLATE_CASES) + "\n")
    (directory / "thinking.json").write_text(json.dumps(THINKING_CASES) + "\n")
    (directory / "sampling.json").write_text(json.dumps({
        "logits": SAMPLE_LOGITS,
        "cases": SAMPLING_CASES,
    }) + "\n")
    (directory / "grammar.json").write_text(json.dumps({
        "prefixes": GRAMMAR_PREFIXES,
        "prompt": GEN_FIXTURES["grammar"]["prompt"],
        "max_steps": GEN_FIXTURES["grammar"]["max_steps"],
        "eos": GEN_FIXTURES["grammar"]["eos"],
    }) + "\n")
    (directory / "stops.json").write_text(json.dumps(stops_fixtures()) + "\n")
    (directory / "generation.json").write_text(json.dumps(GEN_FIXTURES) + "\n")
    ref.export(ref.CONFIGS["mini-a"], SEED, directory)


# --------------------------------------------------------------------------
# Checks


class Report:
    def __init__(self) -> None:
        self.failures: dict[str, int] = {}
        self.checked: dict[str, int] = {}

    def check(self, group: str, key: str, actual, expected, note: str = "") -> None:
        self.checked[group] = self.checked.get(group, 0) + 1
        if actual != expected:
            print(f"FAIL {group} {key}: {note} {actual!r} != {expected!r}")
            self.failures[group] = self.failures.get(group, 0) + 1

    def close(self, group: str, key: str, actual: list[float], expected: list[float], rel: float, absolute: float) -> None:
        self.checked[group] = self.checked.get(group, 0) + 1
        if not isinstance(actual, list) or len(actual) != len(expected):
            print(f"FAIL {group} {key}: length")
            self.failures[group] = self.failures.get(group, 0) + 1
            return
        bad = []
        for i, (a, e) in enumerate(zip(actual, expected)):
            tol = max(absolute, rel * abs(e))
            if not isinstance(a, (int, float)) or isinstance(a, bool) or abs(a - e) > tol:
                bad.append((i, a, e, tol))
        if bad:
            i, a, e, tol = bad[0]
            print(f"FAIL {group} {key}[{i}]: {a} != {e} (tol {tol}, {len(bad)} bad)")
            self.failures[group] = self.failures.get(group, 0) + 1


def load_records(path: Path) -> dict:
    records = {}
    for line in path.read_text().splitlines():
        name, sep, raw = line.partition(" ")
        if sep:
            records[name] = json.loads(raw)
    return records


def cache_flat(cache: dict, li: int, total_positions: int, window: int | None) -> tuple[list[float], list[float]]:
    keys: list[float] = []
    values: list[float] = []
    layer = cache["layers"][li]
    kv = len(layer["k"])
    length = len(layer["k"][0])
    start = 0 if window is None else max(0, length - window)
    stored = length - start
    for l in range(stored):
        pos = start + l
        for h in range(kv):
            keys.extend(layer["k"][h][pos])
            values.extend(layer["v"][h][pos])
    return keys, values


def check_cpu(records: dict, directory: Path) -> int:
    rep = Report()
    gen = gen_tokenizer()
    full = full_tokenizer()
    cfg = ref.CONFIGS["mini-a"]
    model = ReferenceModel(cfg)
    window = cfg.window
    weights = ref.build_weights(cfg, SEED)
    probe_seq = GEN_FIXTURES["offsets"]["seq"][:5]
    full_rows = ref.forward(cfg, weights, probe_seq)["logits"]
    cached_rows = ref_rows(model, probe_seq)
    for pos in range(len(probe_seq)):
        row = full_rows[pos * cfg.vocab:(pos + 1) * cfg.vocab]
        if cached_rows[pos] != row:
            raise AssertionError(f"ReferenceModel differs from glimmer.py forward at position {pos}")

    # ---- tokenizer
    cases = json.loads((directory / "tokenizer_cases.json").read_text())
    group = "3/synthetic/tokenizer"
    rep.check(group, "gen.vocab_size", records.get("tokenizer.gen.vocab_size"), toklib.fixture_vocab_size(toklib.gen_fixture()))
    rep.check(group, "full.vocab_size", records.get("tokenizer.full.vocab_size"), toklib.fixture_vocab_size(toklib.full_fixture()))
    for which, tok in (("gen", gen), ("full", full)):
        for i, text in enumerate(cases["encode"][which]):
            expected_ids = tok.encode(text)
            rep.check(group, f"{which}.encode.{i}", records.get(f"tokenizer.{which}.encode.{i}"), expected_ids)
            rep.check(group, f"{which}.decode.{i}", records.get(f"tokenizer.{which}.decode.{i}"), tok.decode(expected_ids))
    for i, ids in enumerate(cases["detok"]):
        streaming = toklib.Streaming(gen)
        deltas = []
        for token_id in ids:
            deltas.append(streaming.add(token_id))
        # detok fixture ids are gen ids (with specials beyond 42)
        rep.check(group, f"detok.{i}", records.get(f"tokenizer.gen.detok.{i}"), deltas)
    expected_errors = {
        "json": "tokenizer-json",
        "schema": "tokenizer-schema",
        "type": "tokenizer-type",
        "vocab": "tokenizer-vocab",
        "merge": "tokenizer-merge",
        "merge-missing": "tokenizer-merge",
        "special": "tokenizer-special",
        "special-id": "tokenizer-special",
        "special-vocab": "tokenizer-special",
        "encode-gen": "tokenizer-char",
        "encode-full": "tokenizer-char",
        "decode-gen": "tokenizer-id",
        "segment-gen": "tokenizer-id",
    }
    for key, code in expected_errors.items():
        rep.check(group, f"error.{key}", records.get(f"tokenizer.error.{key}"), code)

    # ---- template
    group = "3/synthetic/template"
    for case in json.loads((directory / "template.json").read_text()):
        name = case["name"]
        status, value = render_chat(case["messages"], case["options"])
        if status == "ok":
            rep.check(group, f"{name}.text", records.get(f"template.{name}.text"), value)
        else:
            rep.check(group, f"{name}.error", records.get(f"template.{name}.error"), value)
    template_checks = {
        "basic": ('<|start|>system<|message|>You are a careful assistant.\n\n# Reasoning\nEffort: high. Think carefully in the to=self channel.<|eom|>', '<|start|>assistant<|message|>Hi there.<|eom|><|start|>assistant'),
        "no-thinking": ('<|start|>system<|message|>System prompt.<|eom|>', '<|start|>assistant<|message|>Answer.<|eom|><|start|>assistant<|message|>'),
        "tools": ('<|start|>system<|message|>You are a careful assistant.\n\n<atem:function_definitions>\n<atem:function name="bash">Run a command.<atem:parameters>{"command":"string"}</atem:parameters></atem:function>\n</atem:function_definitions>', None),
    }
    for name, (head, tail) in template_checks.items():
        text = records.get(f"template.{name}.text")
        if not isinstance(text, str) or not text.startswith(head) or (tail is not None and not text.endswith(tail)):
            raise AssertionError(f"template fixture {name} does not match the frozen policy: {text!r}")

    # ---- thinking
    group = "3/synthetic/thinking"
    thinking_expected = {
        "basic": ("<think>let me think</think>", True),
        "tool-suppress": ("ok", True),
        "unterminated-think": ("<think>reason only</think>", False),
        "head-tail": ("to=user stray", False),
        "start-closes-think": ("<think>r</think>a", False),
        "partial-suffix": ("xafter", True),
        "empty-to-prefix": ("<think>think</think>", True),
        "utf8-multibyte": ("h\u00e9llo \u2014 \u4e16\u754cdone", False),
    }
    for case in json.loads((directory / "thinking.json").read_text()):
        name = case["name"]
        splitter = Splitter()
        s_all = ""
        for i, chunk in enumerate(case["chunks"]):
            s, v = splitter.feed(chunk)
            s_all += s
            rep.check(group, f"{name}.feed.{i}.stream", records.get(f"thinking.{name}.feed.{i}.stream"), s)
            rep.check(group, f"{name}.feed.{i}.visible", records.get(f"thinking.{name}.feed.{i}.visible"), v)
        s, v = splitter.finish()
        rep.check(group, f"{name}.finish.stream", records.get(f"thinking.{name}.finish.stream"), s)
        rep.check(group, f"{name}.finish.visible", records.get(f"thinking.{name}.finish.visible"), v)
        rep.check(group, f"{name}.stopped", records.get(f"thinking.{name}.stopped"), splitter.stopped)
        if name in thinking_expected:
            want_text, want_stopped = thinking_expected[name]
            joined = s_all + s
            if joined != want_text or splitter.stopped != want_stopped:
                raise AssertionError(f"thinking fixture {name}: {joined!r} stopped={splitter.stopped}")
        if name == "header-flush" and len(s_all + s) <= 96:
            raise AssertionError("thinking fixture header-flush did not flush a long header")
        if name == "tool-suppress" and "atem:invoke" in (s_all + s):
            raise AssertionError("thinking fixture tool-suppress leaked tool text")

    # ---- greedy
    group = "3/synthetic/greedy"
    greedy_cfg = GEN_FIXTURES["greedy"]
    result = greedy_run(model, gen, greedy_cfg["prompt"], greedy_cfg["max_tokens"], [EOS_EOT, EOS_END], [], False,
                        seed=greedy_cfg["seed"])
    if result["reason"] not in ("max-tokens", "stop-token") or len(result["tokens"]) == 0:
        raise AssertionError(f"greedy oracle produced no usable output: {result}")
    if result["reason"] == "max-tokens" and len(result["tokens"]) != greedy_cfg["max_tokens"]:
        raise AssertionError("greedy oracle did not reach max_tokens")
    rep.check(group, "tokens", records.get("greedy.tokens"), result["tokens"])
    rep.check(group, "text", records.get("greedy.text"), result["text"])
    rep.check(group, "reason", records.get("greedy.reason"), result["reason"])

    # ---- sampling
    group = "3/synthetic/sampling"
    sampling = json.loads((directory / "sampling.json").read_text())
    for case in sampling["cases"]:
        state = case["seed"]
        tokens = []
        for _ in range(case["draws"]):
            token, state = sample(sampling["logits"], case["temperature"], case["top_k"], case["top_p"], state)
            tokens.append(token)
        rep.check(group, f"{case['name']}.tokens", records.get(f"sampling.{case['name']}.tokens"), tokens)
        rep.check(group, f"{case['name']}.rng", records.get(f"sampling.{case['name']}.rng"), state)
    distinct = set()
    for case in sampling["cases"]:
        if case["temperature"] > 0.0:
            state = case["seed"]
            for _ in range(case["draws"]):
                token, state = sample(sampling["logits"], case["temperature"], case["top_k"], case["top_p"], state)
                distinct.add(token)
    if len(distinct) < 3:
        raise AssertionError(f"sampling fixtures only sample {len(distinct)} distinct tokens")
    sampling_errors = {
        "temperature": "sampling-temperature",
        "top-k": "sampling-top-k",
        "top-p-zero": "sampling-top-p",
        "top-p-high": "sampling-top-p",
        "seed": "sampling-seed",
        "logits": "sampling-logits",
    }
    for key, code in sampling_errors.items():
        rep.check(group, f"error.{key}", records.get(f"sampling.error.{key}"), code)

    # ---- stops
    group = "3/synthetic/stops"
    for case in json.loads((directory / "stops.json").read_text()):
        if case["name"] == "max-token":
            expected = greedy_run(model, gen, case["prompt"], case["max_tokens"], case["stop_tokens"],
                                  case["stop_strings"], case["stop_reasoning"], seed=case["seed"])
        else:
            expected = greedy_run(model, gen, case["prompt"], case["max_tokens"], case["stop_tokens"],
                                  case["stop_strings"], case["stop_reasoning"], teacher=case["teacher"],
                                  seed=case["seed"])
        name = case["name"]
        want_reason, want_text = STOP_EXPECTATIONS[name]
        if expected["reason"] != want_reason:
            raise AssertionError(f"stops fixture {name}: oracle reason {expected['reason']!r} != {want_reason!r}")
        if want_text is not None and expected["text"] != want_text:
            raise AssertionError(f"stops fixture {name}: oracle text {expected['text']!r} != {want_text!r}")
        if name == "max-token" and len(expected["tokens"]) != 3:
            raise AssertionError("stops fixture max-token: oracle did not reach the token budget")
        rep.check(group, f"{name}.tokens", records.get(f"stops.{name}.tokens"), expected["tokens"])
        rep.check(group, f"{name}.text", records.get(f"stops.{name}.text"), expected["text"])
        rep.check(group, f"{name}.reason", records.get(f"stops.{name}.reason"), expected["reason"])
    stops_errors = {
        "max-tokens": "options-max-tokens",
        "chunk": "options-chunk",
        "cancel": "options-cancel",
        "prompt": "prompt-empty",
    }
    for key, code in stops_errors.items():
        rep.check(group, f"error.{key}", records.get(f"stops.error.{key}"), code)

    # ---- grammar
    group = "3/synthetic/grammar"
    grammar = json.loads((directory / "grammar.json").read_text())
    for i, prefix in enumerate(grammar["prefixes"]):
        rep.check(group, f"mask.{i}", records.get(f"grammar.mask.{i}"), grammar_allowed(gen, prefix, grammar["eos"]))
    cache = model.cache()
    logits = None
    for token in grammar["prompt"]:
        logits = model.step(token, cache)
    state_text = ""
    tokens = []
    reason = "max-steps"
    for _ in range(grammar["max_steps"]):
        allowed = grammar_allowed(gen, state_text, grammar["eos"])
        masked = [logits[i] if i in set(allowed) else -1.0e30 for i in range(len(logits))]
        pick = argmax_index(masked)
        if pick == grammar["eos"]:
            reason = "eos"
            break
        logits = model.step(pick, cache)
        tokens.append(pick)
        state_text += gen.segment(pick)
    if reason != "eos":
        raise AssertionError(f"grammar run did not hit EOS: {reason}")
    doc = json.loads(gen.decode(tokens))
    if sorted(doc) != ["count", "name", "note", "ok", "score", "tags"]:
        raise AssertionError(f"grammar run keys wrong: {sorted(doc)}")
    if not (1 <= len(doc["name"]) <= 4) or not isinstance(doc["ok"], bool) or doc["note"] is not None:
        raise AssertionError(f"grammar run values wrong: {doc}")
    if not (isinstance(doc["tags"], list) and len(doc["tags"]) <= 2):
        raise AssertionError(f"grammar run tags wrong: {doc['tags']}")
    rep.check(group, "run.tokens", records.get("grammar.run.tokens"), tokens)
    rep.check(group, "run.text", records.get("grammar.run.text"), gen.decode(tokens))
    rep.check(group, "run.reason", records.get("grammar.run.reason"), reason)
    rep.check(group, "error.steps", records.get("grammar.error.steps"), "grammar-steps")

    # ---- prefill
    group = "3/synthetic/prefill"
    seq = GEN_FIXTURES["prefill"]["seq"]
    ref_logits_seq, _ = ref_last_logits(model, seq)
    rep.close(group, "one.logits", records.get("prefill.one.logits"), ref_logits_seq, 2e-5, 2e-5)
    rep.close(group, "chunked.logits", records.get("prefill.chunked.logits"), ref_logits_seq, 2e-5, 2e-5)
    rep.close(group, "chunked_vs_one", records.get("prefill.chunked.logits"), records.get("prefill.one.logits"), 2e-5, 2e-5)
    rep.check(group, "chunked.offset", records.get("prefill.chunked.offset"), len(seq))
    rep.close(group, "graph.logits", records.get("prefill.graph.logits"), ref_logits_seq, 2e-5, 2e-5)
    cache = model.cache()
    for token in seq:
        model.step(token, cache)
    for li, kind in enumerate(cfg.layers):
        keys_expected, values_expected = cache_flat(cache, li, len(seq), window if kind == "sliding" else None)
        for which in ("one", "chunked"):
            rep.close(group, f"{which}.cache.{li}.keys", records.get(f"prefill.{which}.cache.{li}.keys"), keys_expected, 2e-5, 2e-5)
            rep.close(group, f"{which}.cache.{li}.values", records.get(f"prefill.{which}.cache.{li}.values"), values_expected, 2e-5, 2e-5)

    # ---- chunking
    group = "3/synthetic/chunking"
    window = cfg.window
    steps = [2, 2, 1, 1, 1]
    seq = GEN_FIXTURES["prefill"]["seq"]
    offset = 0
    for i, size in enumerate(steps):
        offset += size
        lengths = [offset if kind == "full" else min(offset, window) for kind in cfg.layers]
        rep.check(group, f"step.{i}.offset", records.get(f"chunking.step.{i}.offset"), offset)
        rep.check(group, f"step.{i}.lengths", records.get(f"chunking.step.{i}.lengths"), lengths)
        prefix_cache = model.cache()
        for token in seq[:offset]:
            model.step(token, prefix_cache)
        for li, kind in enumerate(cfg.layers):
            keys_expected, values_expected = cache_flat(prefix_cache, li, offset, window if kind == "sliding" else None)
            rep.close(group, f"step.{i}.cache.{li}.keys", records.get(f"chunking.step.{i}.cache.{li}.keys"),
                      keys_expected, 2e-5, 2e-5)
            rep.close(group, f"step.{i}.cache.{li}.values", records.get(f"chunking.step.{i}.cache.{li}.values"),
                      values_expected, 2e-5, 2e-5)

    # ---- mixed continuous batching (chunk lane + decode lane in one forward)
    group = "3/synthetic/mixed"
    mixed_seq = GEN_FIXTURES["cached"]["seq"]
    all_rows = ref_rows(model, mixed_seq)
    rep.check(group, "lane.0.offset", records.get("mixed.lane.0.offset"), 6)
    rep.check(group, "lane.1.offset", records.get("mixed.lane.1.offset"), 4)
    rep.close(group, "lane.0.logits", records.get("mixed.lane.0.logits"), all_rows[5], 2e-5, 2e-5)
    rep.close(group, "lane.1.logits", records.get("mixed.lane.1.logits"), all_rows[3], 2e-5, 2e-5)
    rep.close(group, "lane.0.vs_serial", records.get("mixed.lane.0.logits"),
              records.get("mixed.serial.0.logits"), 1e-3, 1e-3)
    rep.close(group, "lane.1.vs_serial", records.get("mixed.lane.1.logits"),
              records.get("mixed.serial.1.logits"), 1e-3, 1e-3)
    rep.check(group, "lane.0.argmax", records.get("mixed.lane.0.argmax"),
              argmax_index(records.get("mixed.serial.0.logits") or []))
    rep.check(group, "lane.1.argmax", records.get("mixed.lane.1.argmax"),
              argmax_index(records.get("mixed.serial.1.logits") or []))
    rep.check(group, "serial.0.argmax", records.get("mixed.serial.0.argmax"),
              argmax_index(all_rows[5]))
    rep.check(group, "serial.1.argmax", records.get("mixed.serial.1.argmax"),
              argmax_index(all_rows[3]))
    for li, kind in enumerate(cfg.layers):
        prefix_cache = model.cache()
        for token in mixed_seq[:6]:
            model.step(token, prefix_cache)
        keys_expected, values_expected = cache_flat(prefix_cache, li, 6, window if kind == "sliding" else None)
        rep.close(group, f"lane.0.cache.{li}.keys", records.get(f"mixed.lane.0.cache.{li}.keys"),
                  keys_expected, 2e-5, 2e-5)
        rep.close(group, f"lane.0.cache.{li}.values", records.get(f"mixed.lane.0.cache.{li}.values"),
                  values_expected, 2e-5, 2e-5)
        prefix_cache_b = model.cache()
        for token in mixed_seq[:4]:
            model.step(token, prefix_cache_b)
        keys_b, values_b = cache_flat(prefix_cache_b, li, 4, window if kind == "sliding" else None)
        rep.close(group, f"lane.1.cache.{li}.keys", records.get(f"mixed.lane.1.cache.{li}.keys"),
                  keys_b, 2e-5, 2e-5)
        rep.close(group, f"lane.1.cache.{li}.values", records.get(f"mixed.lane.1.cache.{li}.values"),
                  values_b, 2e-5, 2e-5)
    rep.check(group, "greedy.0.argmax", records.get("mixed.greedy.0.argmax"),
              argmax_index(all_rows[5]))
    rep.check(group, "greedy.1.argmax", records.get("mixed.greedy.1.argmax"),
              argmax_index(all_rows[3]))
    rep.check(group, "greedy.0.logits_len", records.get("mixed.greedy.0.logits_len"), 0)
    rep.check(group, "greedy.1.logits_len", records.get("mixed.greedy.1.logits_len"), 0)

    # ---- decode
    group = "3/synthetic/decode"
    decode_cfg = GEN_FIXTURES["decode"]
    seq = decode_cfg["seq"]
    prefix = decode_cfg["prefix"]
    rows = ref_rows(model, seq)
    for pos in range(prefix, len(seq)):
        rep.close(group, f"logits.{pos}", records.get(f"decode.logits.{pos}"), rows[pos], 2e-5, 2e-5)
    lengths = [len(seq) if kind == "full" else min(len(seq), window) for kind in cfg.layers]
    rep.check(group, "lengths", records.get("decode.lengths"), lengths)
    rep.check(group, "offset", records.get("decode.offset"), len(seq))
    decode_errors = {
        "token-empty": "token-empty",
        "cache-layers": "cache-layers",
        "cache-shape-length": "cache-shape",
        "cache-shape-keys": "cache-shape",
        "cache-shape-ring": "cache-shape",
        "context-length": "context-length",
        "token-range": "token-range",
        "batch-length": "batch-length",
    }
    for key, code in decode_errors.items():
        rep.check(group, f"error.{key}", records.get(f"decode.error.{key}"), code)

    # ---- offsets (pure single-token decode from empty cache)
    group = "3/synthetic/offsets"
    seq = GEN_FIXTURES["offsets"]["seq"]
    offset = 0
    for i, token in enumerate(seq):
        offset += 1
        lengths = [offset if kind == "full" else min(offset, window) for kind in cfg.layers]
        rep.check(group, f"step.{i}.offset", records.get(f"offsets.step.{i}.offset"), offset)
        rep.check(group, f"step.{i}.lengths", records.get(f"offsets.step.{i}.lengths"), lengths)
        rep.close(group, f"step.{i}.logits", records.get(f"offsets.step.{i}.logits"), rows[i], 2e-5, 2e-5)

    # ---- wraparound
    group = "3/synthetic/wraparound"
    seq = GEN_FIXTURES["wraparound"]["seq"]
    lengths = [len(seq) if kind == "full" else min(len(seq), window) for kind in cfg.layers]
    rep.check(group, "lengths", records.get("wraparound.lengths"), lengths)
    rep.close(group, "logits", records.get("wraparound.logits"), ref_rows(model, seq)[-1], 2e-5, 2e-5)
    cache = model.cache()
    for token in seq:
        model.step(token, cache)
    for li, kind in enumerate(cfg.layers):
        keys_expected, values_expected = cache_flat(cache, li, len(seq), window if kind == "sliding" else None)
        rep.close(group, f"layer.{li}.keys", records.get(f"wraparound.layer.{li}.keys"), keys_expected, 2e-5, 2e-5)
        rep.close(group, f"layer.{li}.values", records.get(f"wraparound.layer.{li}.values"), values_expected, 2e-5, 2e-5)

    # ---- cancel-restart
    group = "3/synthetic/cancel-restart"
    prefill_cfg = GEN_FIXTURES["cancel_prefill"]
    full = greedy_run(model, gen, prefill_cfg["prompt"], prefill_cfg["max_tokens"], [EOS_EOT, EOS_END], [], False,
                      seed=1)
    rep.check(group, "prefill.tokens", records.get("cancel.prefill.tokens"), [])
    rep.check(group, "prefill.text", records.get("cancel.prefill.text"), "")
    rep.check(group, "prefill.reason", records.get("cancel.prefill.reason"), "cancelled")
    rep.check(group, "prefill.offset", records.get("cancel.prefill.offset"), 2)
    rep.close(group, "prefill.logits", records.get("cancel.prefill.logits"), ref_rows(model, prefill_cfg["prompt"])[1], 2e-5, 2e-5)
    rep.close(group, "prefill.fresh", records.get("cancel.prefill.fresh.logits"), records.get("cancel.prefill.logits"), 2e-5, 2e-5)
    rep.close(group, "prefill.fresh_ref", records.get("cancel.prefill.fresh.logits"), ref_rows(model, prefill_cfg["prompt"])[1], 2e-5, 2e-5)
    for field in ("tokens", "text", "reason"):
        rep.check(group, f"prefill.full.{field}", records.get(f"cancel.prefill.full.{field}"), full[field])
    rep.close(group, "prefill.full.logits", records.get("cancel.prefill.full.logits"), full["logits"], 2e-5, 2e-5)
    for field in ("tokens", "text", "reason"):
        rep.check(group, f"prefill.resumed.{field}", records.get(f"cancel.prefill.resumed.{field}"),
                  records.get(f"cancel.prefill.full.{field}"))
    rep.close(group, "prefill.resumed.logits", records.get("cancel.prefill.resumed.logits"),
              records.get("cancel.prefill.full.logits"), 2e-5, 2e-5)

    decode_cfg = GEN_FIXTURES["cancel_decode"]
    full = greedy_run(model, gen, decode_cfg["prompt"], decode_cfg["max_tokens"], [EOS_EOT, EOS_END], [], False, seed=1)
    cancelled = greedy_run(model, gen, decode_cfg["prompt"], decode_cfg["max_tokens"], [EOS_EOT, EOS_END], [], False,
                           cancel_after=decode_cfg["cancel_after"], seed=1)
    rep.check(group, "decode.tokens", records.get("cancel.decode.tokens"), cancelled["tokens"])
    rep.check(group, "decode.text", records.get("cancel.decode.text"), cancelled["text"])
    rep.check(group, "decode.reason", records.get("cancel.decode.reason"), "cancelled")
    rep.check(group, "decode.offset", records.get("cancel.decode.offset"), len(decode_cfg["prompt"]) + decode_cfg["cancel_after"])
    rep.close(group, "decode.logits", records.get("cancel.decode.logits"), cancelled["logits"], 2e-5, 2e-5)
    prefix_tokens = decode_cfg["prompt"] + cancelled["tokens"]
    rep.close(group, "decode.fresh.logits", records.get("cancel.decode.fresh.logits"), cached_last_logits(model, prefix_tokens), 2e-5, 2e-5)
    rep.close(group, "decode.fresh_ref", records.get("cancel.decode.fresh.logits"), cancelled["logits"], 2e-5, 2e-5)
    for field in ("tokens", "text", "reason"):
        rep.check(group, f"decode.full.{field}", records.get(f"cancel.decode.full.{field}"), full[field])
    rep.close(group, "decode.full.logits", records.get("cancel.decode.full.logits"), full["logits"], 2e-5, 2e-5)
    for field in ("tokens", "text", "reason"):
        rep.check(group, f"decode.resumed.{field}", records.get(f"cancel.decode.resumed.{field}"),
                  records.get(f"cancel.decode.full.{field}"))
    rep.close(group, "decode.resumed.logits", records.get("cancel.decode.resumed.logits"),
              records.get("cancel.decode.full.logits"), 2e-5, 2e-5)

    return finish(rep, [
        "3/synthetic/tokenizer", "3/synthetic/template", "3/synthetic/thinking", "3/synthetic/greedy",
        "3/synthetic/sampling", "3/synthetic/stops", "3/synthetic/grammar", "3/synthetic/prefill",
        "3/synthetic/chunking", "3/synthetic/mixed", "3/synthetic/decode", "3/synthetic/offsets",
        "3/synthetic/wraparound",
        "3/synthetic/cancel-restart",
    ])


def ref_rows(model: ReferenceModel, seq: list[int]) -> list[list[float]]:
    cache = model.cache()
    out = []
    for token in seq:
        out.append(model.step(token, cache))
    return out


def cached_last_logits(model: ReferenceModel, seq: list[int]) -> list[float]:
    return ref_rows(model, seq)[-1]


def ref_last_logits(model: ReferenceModel, seq: list[int]) -> tuple[list[float], list[list[float]]]:
    rows = ref_rows(model, seq)
    return rows[-1], rows


def check_gpu(records: dict, directory: Path) -> int:
    rep = Report()
    cfg = ref.CONFIGS["mini-a"]
    model = ReferenceModel(cfg)
    rel, absolute = 2e-2, 5e-2

    group = "3/metal/cached-equivalence"
    seq = GEN_FIXTURES["cached"]["seq"]
    expected = cached_last_logits(model, seq)
    rep.close(group, "prefill.logits", records.get("metal.cached.prefill.logits"), expected, rel, absolute)
    rep.close(group, "decode.logits", records.get("metal.cached.decode.logits"), expected, rel, absolute)
    rep.close(group, "graph.logits", records.get("metal.cached.graph.logits"), expected, rel, absolute)
    rep.close(group, "prefill_vs_decode", records.get("metal.cached.prefill.logits"),
              records.get("metal.cached.decode.logits"), rel, absolute)

    group = "3/metal/batched-equivalence"
    batch = GEN_FIXTURES["batch"]
    steps = batch["steps"]
    expected_by_lane = []
    for lane_key in ("lane_a", "lane_b"):
        prompt = batch[lane_key]
        cache = model.cache()
        logits = None
        for token in prompt:
            logits = model.step(token, cache)
        tokens = []
        for _ in range(steps):
            pick = argmax_index(logits)
            tokens.append(pick)
            logits = model.step(pick, cache)
        expected_by_lane.append((tokens, logits))
    for lane in (0, 1):
        tokens_expected, logits_expected = expected_by_lane[lane]
        rep.check(group, f"lane.{lane}.tokens", records.get(f"metal.batch.lane.{lane}.tokens"), tokens_expected)
        rep.check(group, f"lane.{lane}.seq_tokens", records.get(f"metal.batch.seq.lane.{lane}.tokens"), tokens_expected)
        rep.close(group, f"lane.{lane}.logits", records.get(f"metal.batch.lane.{lane}.logits"), logits_expected, rel, absolute)
        rep.close(group, f"lane.{lane}.seq_logits", records.get(f"metal.batch.seq.lane.{lane}.logits"), logits_expected, rel, absolute)
        rep.close(group, f"lane.{lane}.full_logits", records.get(f"metal.batch.full.lane.{lane}.logits"), logits_expected, rel, absolute)
        rep.close(group, f"lane.{lane}.batch_vs_full", records.get(f"metal.batch.lane.{lane}.logits"),
                  records.get(f"metal.batch.full.lane.{lane}.logits"), rel, absolute)
        rep.check(group, f"greedy.lane.{lane}.tokens", records.get(f"metal.greedy.lane.{lane}.tokens"), tokens_expected)
        rep.check(group, f"greedy.lane.{lane}.argmax", records.get(f"metal.greedy.lane.{lane}.argmax"),
                  argmax_index(logits_expected))
        rep.check(group, f"greedy.lane.{lane}.logits_empty", records.get(f"metal.greedy.lane.{lane}.logits_empty"), 0)
    seq = GEN_FIXTURES["cached"]["seq"]
    rows = ref_rows(model, seq)
    rep.close(group, "mixed.lane.0.logits", records.get("metal.mixed.lane.0.logits"), rows[5], rel, absolute)
    rep.close(group, "mixed.lane.1.logits", records.get("metal.mixed.lane.1.logits"), rows[3], rel, absolute)
    rep.close(group, "mixed.lane.0.vs_serial", records.get("metal.mixed.lane.0.logits"),
              records.get("metal.mixed.serial.0.logits"), rel, absolute)
    rep.close(group, "mixed.lane.1.vs_serial", records.get("metal.mixed.lane.1.logits"),
              records.get("metal.mixed.serial.1.logits"), rel, absolute)
    rep.check(group, "mixed.lane.0.argmax", records.get("metal.mixed.lane.0.argmax"),
              argmax_index(rows[5]))
    rep.check(group, "mixed.lane.1.argmax", records.get("metal.mixed.lane.1.argmax"),
              argmax_index(rows[3]))
    rep.check(group, "mixed.serial.0.argmax", records.get("metal.mixed.serial.0.argmax"),
              argmax_index(rows[5]))
    rep.check(group, "mixed.serial.1.argmax", records.get("metal.mixed.serial.1.argmax"),
              argmax_index(rows[3]))
    rep.check(group, "mixed.lane.0.offset", records.get("metal.mixed.lane.0.offset"), 6)
    rep.check(group, "mixed.lane.1.offset", records.get("metal.mixed.lane.1.offset"), 4)
    rep.check(group, "mixed.greedy.0.argmax", records.get("metal.mixed.greedy.0.argmax"),
              argmax_index(rows[5]))
    rep.check(group, "mixed.greedy.1.argmax", records.get("metal.mixed.greedy.1.argmax"),
              argmax_index(rows[3]))
    rep.check(group, "mixed.greedy.0.logits_len", records.get("metal.mixed.greedy.0.logits_len"), 0)
    rep.check(group, "mixed.greedy.1.logits_len", records.get("metal.mixed.greedy.1.logits_len"), 0)
    return finish(rep, [group for group in ("3/metal/cached-equivalence", "3/metal/batched-equivalence")])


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
    print("usage: stage3_oracle.py prepare DIR | check ACTUAL cpu|gpu", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
