#!/usr/bin/env python3
"""Three identical streaming chat requests over HTTP to an xinfer serve_glimmer: cold, warm
(first continuation after the commit fills the hot cache) and warm2 (steady state, after the
one-time first-warm kernel compiles).

Prints one JSON line per label with ttft_ms (first delta), total_ms, deltas and text head.
usage: warm.py URL TOKENS REPEATS
"""
import json
import sys
import time
import urllib.request

FILLER = " The quick brown fox jumps over the lazy dog 0123456789."
URL = sys.argv[1]
TOKENS = int(sys.argv[2])
REPEATS = int(sys.argv[3])


def body():
    content = "Read this and reply with the last word:\n" + FILLER * REPEATS
    return {"model": "Muse-Glimmer-1.5-30B-oQ4e",
            "messages": [{"role": "user", "content": content}],
            "max_tokens": TOKENS, "temperature": 0.0, "stream": True,
            "chat_template_kwargs": {"enable_thinking": True, "preserve_thinking": True,
                                     "reasoning_effort": "low"}}


def once():
    req = urllib.request.Request(URL + "/v1/chat/completions", data=json.dumps(body()).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    started = time.perf_counter()
    first = None
    deltas = 0
    text = ""
    with urllib.request.urlopen(req, timeout=3600) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                chunk = json.loads(data)
            except json.JSONDecodeError:
                continue
            for ch in chunk.get("choices") or []:
                d = ch.get("delta") or {}
                piece = d.get("content") or d.get("reasoning_content") or ""
                if piece:
                    if first is None:
                        first = time.perf_counter() - started
                    deltas += 1
                    text += piece
    ended = time.perf_counter() - started
    return {"ttft_ms": round(first * 1000) if first else None, "total_ms": round(ended * 1000),
            "deltas": deltas, "text": text[:80]}


for label in ("cold", "warm", "warm2"):
    print(label, json.dumps(once()), flush=True)
