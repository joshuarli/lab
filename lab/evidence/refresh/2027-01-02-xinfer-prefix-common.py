#!/usr/bin/env python3
"""Measure the shared token prefix of the workload's first-turn prompts (system + tool schema
vs task text). CPU only. usage: prefix-common.py TASKS_JSON TOKENIZER_DIR"""
from __future__ import annotations

import json
import sys
from pathlib import Path

tasks = json.loads(Path(sys.argv[1]).read_text())
meta = Path(sys.argv[2])
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained(str(meta), local_files_only=True)
system = tasks["system"]
tools = tasks["tools"]
rendered = []
for task in tasks["tasks"][:4]:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": task["prompt"]}]
    kwargs = {"add_generation_prompt": True, "tools": tools} if False else {"add_generation_prompt": True}
    try:
        text = tok.apply_chat_template(messages, tokenize=False, **kwargs)
    except Exception as exc:
        print("template with tools failed:", repr(exc))
        text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    ids = tok.encode(text, add_special_tokens=False)
    rendered.append((task["id"], ids))
    print(task["id"], "tokens", len(ids))
base = [i for i in rendered[0][1]]
for name, ids in rendered[1:]:
    common = 0
    while common < min(len(base), len(ids)) and base[common] == ids[common]:
        common += 1
    print("common prefix", rendered[0][0], "vs", name, "=", common)
