#!/usr/bin/env python3
"""Measure a running oMLX 0.8.8 server on the same prompts as glimmer_real_speed.py.

External reference arm only (the XINF-7 runtime/milestone comparator): sends the
pinned Glimmer prompt through the OpenAI-compatible streaming API, records TTFT,
total time, completion tokens, cached prompt tokens (for warm reuse), and samples the
server process's footprint. Stdlib only; needs an oMLX server already listening.

usage: omlx_speed.py URL MODEL SERVER_PID [2k,16k,128k] [TOKENS] [OUT]
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

FILLER = " The quick brown fox jumps over the lazy dog 0123456789."
REPEATS = {"2k": 140, "8k": 540, "16k": 1080, "128k": 8600}


def footprint_kb(pid: int) -> int | None:
    out = subprocess.run(["footprint", "-p", str(pid)], capture_output=True, text=True).stdout
    m = re.search(r"phys_footprint:\s+([\d.,]+)\s*(KB|MB|GB|bytes)", out)
    if not m:
        return None
    value = float(m.group(1).replace(",", ""))
    unit = m.group(2)
    if unit == "GB":
        value *= 1024 * 1024
    elif unit == "MB":
        value *= 1024
    elif unit == "bytes":
        value /= 1024
    return int(value)


class Sampler(threading.Thread):
    def __init__(self, pid: int) -> None:
        super().__init__(daemon=True)
        self.pid = pid
        self.peak = 0
        self.stop = threading.Event()

    def run(self) -> None:
        while not self.stop.is_set():
            kb = footprint_kb(self.pid)
            if kb and kb > self.peak:
                self.peak = kb
            self.stop.wait(0.5)


def body(name: str, tokens: int) -> dict:
    content = "Read this and reply with the last word:\n" + FILLER * REPEATS[name]
    return {
        "model": "Muse-Glimmer-1.5-30B-oQ4e",
        "messages": [{"role": "user", "content": content}],
        "max_tokens": tokens,
        "temperature": 0.0,
        "stream": True,
        "stream_options": {"include_usage": True},
        "chat_template_kwargs": {"enable_thinking": True, "preserve_thinking": True,
                                 "reasoning_effort": "low"},
    }


def stream_once(url: str, payload: dict) -> dict:
    req = urllib.request.Request(url + "/v1/chat/completions", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    started = time.perf_counter()
    first = None
    last = None
    deltas = 0
    usage = None
    finish = None
    text = ""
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
                if piece:
                    if first is None:
                        first = now
                    deltas += 1
                    last = now
                    text += piece
                if choice.get("finish_reason"):
                    finish = choice["finish_reason"]
    ended = time.perf_counter()
    return {"ttft_ms": round((first - started) * 1000) if first else None,
            "total_ms": round((ended - started) * 1000),
            "first_to_last_ms": round((last - first) * 1000) if first and last else None,
            "deltas": deltas, "usage": usage, "finish": finish, "text_head": text[:80]}


def main() -> int:
    url, model, pid = sys.argv[1], sys.argv[2], int(sys.argv[3])  # noqa: F841 (model: future use)
    names = (sys.argv[4] if len(sys.argv) > 4 else "2k,16k").split(",")
    tokens = int(sys.argv[5]) if len(sys.argv) > 5 else 16
    out = Path(sys.argv[6]) if len(sys.argv) > 6 else None
    result = {"url": url, "tokens": tokens, "cases": {}, "footprint_peak_kb": 0}
    for name in names:
        entry = {}
        for label, payload_name in (("cold", name), ("warm", name)):
            sampler = Sampler(pid)
            sampler.start()
            try:
                entry[label] = stream_once(url, body(payload_name, tokens))
            except Exception as exc:  # pragma: no cover - diagnostic path
                entry[label] = {"error": repr(exc)}
            sampler.stop.set()
            sampler.join(2)
            if sampler.peak > result["footprint_peak_kb"]:
                result["footprint_peak_kb"] = sampler.peak
            print(name, label, json.dumps(entry[label])[:300], flush=True)
        result["cases"][name] = entry
    if out is not None:
        out.write_text(json.dumps(result, indent=1) + "\n")
    print("footprint_peak_kb", result["footprint_peak_kb"], flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
