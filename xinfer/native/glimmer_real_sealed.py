#!/usr/bin/env python3
"""Generate the sealed real-checkpoint prompt fixture (oracle only)."""

from __future__ import annotations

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

    def prompt_ids(b):
        kwargs = dict(tokenize=False, add_generation_prompt=True, current_date=CURRENT_DATE,
                      enable_thinking=True, preserve_thinking=True,
                      reasoning_effort=b["chat_template_kwargs"]["reasoning_effort"])
        if b.get("tools") is not None:
            kwargs["tools"] = b["tools"]
        text = tok.apply_chat_template(b["messages"], **kwargs)
        return list(tok.encode(text, add_special_tokens=False))

    cases = []
    b1 = body([{"role": "user", "content": "Compute 7 * 6. Reply with the number only."}])
    cases.append({"name": "sealed_math", "body": b1, "forced_suffix": None,
                  "positions": [len(prompt_ids(b1)) - 1], "greedy": 2})
    b2 = body([{"role": "system", "content": "You are terse."},
               {"role": "user", "content": "List the three primary colors separated by commas."}], effort="high")
    cases.append({"name": "sealed_list", "body": b2, "forced_suffix": None,
                  "positions": [len(prompt_ids(b2)) - 1], "greedy": 0})
    b3 = body([{"role": "user", "content": "Write only the Python expression for the length of list xs."}])
    cases.append({"name": "sealed_code", "body": b3, "forced_suffix": None,
                  "positions": [len(prompt_ids(b3)) - 1], "greedy": 0})
    for c in cases:
        c["body"] = json.dumps(c["body"], ensure_ascii=False, separators=(",", ":"))
    target = ROOT / "xinfer/fixtures/glimmer-real-sealed.json"
    target.write_text(json.dumps({"current_date": CURRENT_DATE, "cases": cases}, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({c["name"]: len(prompt_ids(json.loads(c["body"]))) for c in cases}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
