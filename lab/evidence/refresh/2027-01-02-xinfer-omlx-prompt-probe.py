#!/usr/bin/env python3
"""oMLX 0.8.8 prompt-eval probe: cold (unique-prefix) prompts at ~1.1K tokens, n=1 and n=4
concurrent, reading oMLX's own usage.prompt_eval_duration / prompt_tokens_per_second and the
client TTFT. Compares against the xinfer chunk-forward qmm floor (13.2 ms/row at 256 rows).

usage: python probe.py URL OUT_JSON [TOKENS]
"""
from __future__ import annotations

import concurrent.futures
import json
import sys
import time
import urllib.request
from pathlib import Path

URL = sys.argv[1]
OUT = Path(sys.argv[2])
TOKENS = int(sys.argv[3]) if len(sys.argv) > 3 else 1100
FILLER = " The quick brown fox jumps over the lazy dog 0123456789."


def make_prompt(unique: int) -> str:
    # Unique first sentence so no prefix is shared between requests; filler to ~TOKENS tokens
    # (filler is ~14 tokens per repeat).
    repeats = max(1, (TOKENS - 60) // 14)
    return f"Session {unique} task {unique * 7919}: read and reply with the last word:\n" + FILLER * repeats


def one(url: str, unique: int) -> dict:
    payload = {
        "model": "Muse-Glimmer-1.5-30B-oQ4e",
        "messages": [{"role": "user", "content": make_prompt(unique)}],
        "max_tokens": 4,
        "temperature": 0.0,
        "stream": True,
        "stream_options": {"include_usage": True},
        "chat_template_kwargs": {"enable_thinking": True, "preserve_thinking": True,
                                 "reasoning_effort": "low"},
    }
    req = urllib.request.Request(url + "/v1/chat/completions", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    started = time.perf_counter()
    first = None
    usage = None
    with urllib.request.urlopen(req, timeout=3600) as response:
        for raw in response:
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
            now = time.perf_counter()
            if chunk.get("usage"):
                usage = chunk["usage"]
            for choice in chunk.get("choices") or []:
                delta = choice.get("delta") or {}
                piece = delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning") or ""
                if piece and first is None:
                    first = now
    ended = time.perf_counter()
    return {"ttft_ms": round((first - started) * 1000) if first else None,
            "total_ms": round((ended - started) * 1000), "usage": usage}


def main() -> int:
    result = {"url": URL, "target_tokens": TOKENS, "cases": {}}
    # kernel/model warm-up with a tiny request
    one(URL, 1)
    for n in (1, 4):
        with concurrent.futures.ThreadPoolExecutor(max_workers=n) as pool:
            futures = [pool.submit(one, URL, 100 + i) for i in range(n)]
            outs = [f.result() for f in futures]
        rows = []
        for o in outs:
            u = o["usage"] or {}
            rows.append({"ttft_ms": o["ttft_ms"], "total_ms": o["total_ms"],
                         "prompt_tokens": u.get("prompt_tokens"),
                         "prompt_eval_duration_s": u.get("prompt_eval_duration"),
                         "prompt_tokens_per_second": u.get("prompt_tokens_per_second"),
                         "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens")})
        result["cases"][f"n{n}"] = rows
        print(f"n={n}", json.dumps(rows), flush=True)
    OUT.write_text(json.dumps(result, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
