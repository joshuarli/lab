#!/usr/bin/env python3
"""Generate the committed real-checkpoint case fixture from pinned metadata (oracle only)."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
META = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".work/tmp/x6/hf"
CURRENT_DATE = "2026-12-25"


def main() -> int:
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(str(META), local_files_only=True)

    def body(messages, tools=None, effort="low"):
        out = {"model": "Muse-Glimmer-1.5-30B-oQ4e", "messages": messages,
               "chat_template_kwargs": {"enable_thinking": True, "preserve_thinking": True,
                                        "reasoning_effort": effort}}
        if tools is not None:
            out["tools"] = tools
        return out

    def tokens_for(b, suffix=None):
        kwargs = dict(tokenize=False, add_generation_prompt=True, current_date=CURRENT_DATE,
                      enable_thinking=True, preserve_thinking=True, reasoning_effort="low")
        if b.get("tools") is not None:
            kwargs["tools"] = b["tools"]
        text = tok.apply_chat_template(b["messages"], **kwargs)
        ids = list(tok.encode(text, add_special_tokens=False))
        if suffix is not None:
            ids += list(tok.encode(suffix, add_special_tokens=False))
        return ids

    qa = body([{"role": "user", "content": "What is 2+2? Reply with one digit."}])
    hi = body([{"role": "user", "content": "Hi"}])
    filler = " The quick brown fox jumps over the lazy dog 0123456789." * 140
    window = body([{"role": "user", "content": "Read this and reply with the last word:\n" + filler}])
    code = body([{"role": "user", "content": "Complete the Python function body only:\ndef add(a, b):\n    return "}])
    tools = body([{"role": "system", "content": "You are a careful assistant."},
                  {"role": "user", "content": "Read the file /work/a.txt with the read_file tool."}],
                 tools=[{"type": "function", "function": {
                     "name": "read_file", "description": "Read a file and return its contents",
                     "parameters": {"type": "object",
                                    "properties": {"path": {"type": "string", "description": "Absolute path of the file to read"}},
                                    "required": ["path"]}}}])
    read_file_tool = [{"type": "function", "function": {
        "name": "read_file", "description": "Read a file and return its contents",
        "parameters": {"type": "object",
                       "properties": {"path": {"type": "string", "description": "Absolute path of the file to read"}},
                       "required": ["path"]}}}]
    tool_messages = [
        {"role": "system", "content": "You are a careful assistant."},
        {"role": "user", "content": "Read the file /work/a.txt with the read_file tool."},
        {"role": "assistant", "content": "", "tool_calls": [
            {"id": "call_1", "type": "function",
             "function": {"name": "read_file", "arguments": {"path": "/work/a.txt"}}}]},
        {"role": "tool", "name": "read_file", "tool_call_id": "call_1",
         "content": "alpha\nbeta\ngamma\n"},
    ]
    # Wire bodies carry tool-call arguments as JSON text (OpenAI); the chat template needs a mapping.
    followup_wire = body(copy.deepcopy(tool_messages), tools=copy.deepcopy(read_file_tool))
    for m in followup_wire["messages"]:
        if "tool_calls" in m:
            for tc in m["tool_calls"]:
                tc["function"]["arguments"] = json.dumps(tc["function"]["arguments"], separators=(",", ":"))
    followup_tpl = body(tool_messages, tools=read_file_tool)
    cases = []
    qa_ids = tokens_for(qa)
    qa_forced_ids = tokens_for(qa, "\n\n4")
    cases.append({"name": "qa", "body": qa, "forced_suffix": None, "positions": list(range(len(qa_ids) - 3, len(qa_ids))), "greedy": 8})
    cases.append({"name": "qa_forced", "body": qa, "forced_suffix": "\n\n4", "positions": list(range(len(qa_ids) - 1, len(qa_forced_ids))), "greedy": 0})
    hi_ids = tokens_for(hi)
    cases.append({"name": "hi", "body": hi, "forced_suffix": None, "positions": [len(hi_ids) - 1], "greedy": 8})
    win_ids = tokens_for(window)
    cases.append({"name": "window", "body": window, "forced_suffix": None, "positions": [len(win_ids) - 1], "greedy": 2})
    code_ids = tokens_for(code, "a + b")
    cases.append({"name": "code_forced", "body": code, "forced_suffix": "a + b", "positions": list(range(len(code_ids) - 4, len(code_ids))), "greedy": 0})
    tools_ids = tokens_for(tools)
    cases.append({"name": "tools", "body": tools, "forced_suffix": None, "positions": [len(tools_ids) - 1], "greedy": 72})
    followup_ids = tokens_for(followup_tpl)
    cases.append({"name": "tools_followup", "body": followup_wire, "forced_suffix": None,
                  "positions": [len(followup_ids) - 1], "greedy": 16})
    lengths = {}
    for c in cases:
        c["body"] = json.dumps(c["body"], ensure_ascii=False, separators=(",", ":"))
    lengths = {c["name"]: len(tokens_for(json.loads(c["body"]) if c["name"] != "tools_followup" else followup_tpl, c["forced_suffix"])) for c in cases}
    target = ROOT / "xinfer/fixtures/glimmer-real-cases.json"
    target.write_text(json.dumps({"current_date": CURRENT_DATE, "cases": cases}, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(lengths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
