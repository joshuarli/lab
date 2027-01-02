"""Fixture builder for the XINF-6 HTTP/SSE transport oracle.

Deterministic fake-logits transcripts from the stage4 fixtures (mini-s config,
full tokenizer, fake logits) plus the request bodies the FX 0.0.20 client
sends and its simplified server-accepted form.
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
import stage4_oracle as s4  # noqa: E402

MODEL = s4.MODEL
TOOL_BASH = s4.TOOL_BASH
TOOL_READ = s4.TOOL_READ

SCRIPT_TEXTS = {
    "stream-tools": '<|start|>assistant to=self<|message|>think<|eom|><|start|>assistant<|message|>hi<|eom|><|start|>assistant to=bash<|message|><atem:invoke name="bash"><atem:parameter name="command">ls</atem:parameter></atem:invoke><|eom|><|eot|>',
    "doc-tools": '<|start|>assistant to=self<|message|>why<|eom|><|start|>assistant<|message|>done<|eom|><|start|>assistant to=bash<|message|><atem:invoke name="bash"><atem:parameter name="command">ls</atem:parameter></atem:invoke><|eom|><|eot|>',
    "stream-a": '<|start|>assistant<|message|>one<|eot|>',
    "stream-b": '<|start|>assistant<|message|>two<|eot|>',
    "doc": 'hello<|eot|>',
    "doc-reasoning": '<|start|>assistant to=self<|message|>why<|eom|><|start|>assistant<|message|>done<|eot|>',
    "fx": '<|start|>assistant to=self<|message|>plan<|eom|><|start|>assistant<|message|>answer<|eot|>',
}


def bodies() -> dict[str, str]:
    def base(**kw):
        out = {"model": MODEL, "messages": [{"role": "user", "content": "ace"}]}
        out.update(kw)
        return json.dumps(out)

    messages = [
        {"role": "system", "content": "You are a helper."},
        {"role": "user", "content": "ace"},
    ]
    fx = {
        "model": MODEL,
        "stream": True,
        "stream_options": {"include_usage": True},
        "messages": messages,
        "max_tokens": 16384,
        "temperature": 1.0,
        "top_p": 0.95,
        "top_k": 20,
        "chat_template_kwargs": {"enable_thinking": True, "preserve_thinking": True,
                                 "reasoning_effort": "low"},
    }
    fx_tools = dict(fx)
    fx_tools["tools"] = [{"type": "function", "function": {
        "name": "bash", "description": "Run a command.",
        "parameters": TOOL_BASH["parameters"]}}]
    fx_accepted = dict(fx)
    fx_accepted.pop("chat_template_kwargs")
    fx_accepted["tools"] = [TOOL_BASH, TOOL_READ]
    fx_accepted["reasoning_effort"] = "low"
    fx_accepted["enable_thinking"] = True
    fx_accepted["preserve_thinking"] = True
    cache_long = [{"role": "user", "content": "alpha " * 120}]
    return {
        "stream-tools": base(stream=True, max_tokens=256, tools=[TOOL_BASH, TOOL_READ]),
        "doc-tools": base(stream=False, max_tokens=256, tools=[TOOL_BASH, TOOL_READ]),
        "stream-a": base(stream=True),
        "stream-b": base(stream=True, max_tokens=64),
        "doc": base(stream=False),
        "doc-reasoning": base(stream=False, max_tokens=64),
        "fx-exact": json.dumps(fx),
        "fx-tools-nested": json.dumps(fx_tools),
        "fx-accepted": json.dumps(fx_accepted),
        "wrong-model": json.dumps({"model": "other",
                                   "messages": [{"role": "user", "content": "hi"}]}),
        "cache-long": base(messages=cache_long, max_tokens=4, temperature=0.0),
    }


def prepare(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    toklib.write_fixture(directory, "tok-full", toklib.full_fixture())
    ref.export(s4.MINI_S, s4.SEED4, directory)
    tok = s4.full_tok()
    scripts = {name: s4.build_script(tok, 1, 64, tok.encode(text))
               for name, text in SCRIPT_TEXTS.items()}
    fixtures = {
        "model": MODEL,
        "chunk": 64,
        "slots": 2,
        "bodies": bodies(),
        "scripts": scripts,
    }
    (directory / "http_fixtures.json").write_text(json.dumps(fixtures) + "\n")


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        prepare(Path(tmp))
        data = json.loads((Path(tmp) / "http_fixtures.json").read_text())
        print("fixtures ok", sorted(data["bodies"]), sorted(data["scripts"]))
