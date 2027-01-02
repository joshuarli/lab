#!/usr/bin/env python3
"""Matched HTTP concurrency probe for xinfer serve_glimmer and oMLX 0.8.8 (same prompt/body).

One non-streaming 1-token request warms the prefix cache, then n=1/2/4 concurrent streaming
chat completions of the same 2K prompt with 8 output tokens each, followed by the same shapes
as non-streaming completions. Per request records delta timestamps and usage; tokens are the
served completion_tokens when the server reports usage, otherwise the delta count. Reports
per-request first-token latency, wall time, and aggregate decode tok/s counted two ways:
  wall: (tokens - n) / (wall_ms - ttft_max_ms)      (same formula as xinfer/native/omlx_speed.py)
  span: (tokens - n) / (max_last_delta - min_first_delta)
usage: conc.py URL OUT.json
"""
import concurrent.futures
import json
import sys
import time
import urllib.request

FILLER = " The quick brown fox jumps over the lazy dog 0123456789."
REPEATS_2K = 140
TOKENS = 8
URL = sys.argv[1]
OUT = sys.argv[2]


def payload(tokens, stream):
    content = "Read this and reply with the last word:\n" + FILLER * REPEATS_2K
    return {"model": "Muse-Glimmer-1.5-30B-oQ4e",
            "messages": [{"role": "user", "content": content}],
            "max_tokens": tokens, "temperature": 0.0, "stream": stream,
            "chat_template_kwargs": {"enable_thinking": True, "preserve_thinking": True,
                                     "reasoning_effort": "low"}}


def once(stream):
    data = json.dumps(payload(TOKENS, stream)).encode()
    req = urllib.request.Request(URL + "/v1/chat/completions", data=data,
                                 headers={"Content-Type": "application/json"}, method="POST")
    started = time.perf_counter()
    if not stream:
        with urllib.request.urlopen(req, timeout=3600) as resp:
            doc = json.loads(resp.read().decode())
        ended = time.perf_counter()
        usage = doc.get("usage")
        tokens = (usage or {}).get("completion_tokens")
        return {"stream": False, "started": started, "ended": ended,
                "total_ms": round((ended - started) * 1000), "tokens": tokens}
    first = last = None
    deltas = 0
    usage = None
    with urllib.request.urlopen(req, timeout=3600) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            body = line[5:].strip()
            if body == "[DONE]":
                break
            try:
                chunk = json.loads(body)
            except json.JSONDecodeError:
                continue
            now = time.perf_counter()
            if chunk.get("usage"):
                usage = chunk["usage"]
            for choice in chunk.get("choices") or []:
                delta = choice.get("delta") or {}
                piece = (delta.get("content") or delta.get("reasoning_content")
                         or delta.get("reasoning") or "")
                if piece:
                    if first is None:
                        first = now
                    deltas += 1
                    last = now
    ended = time.perf_counter()
    tokens = (usage or {}).get("completion_tokens") or deltas
    return {"stream": True, "started": started, "first": first, "last": last, "ended": ended,
            "ttft_ms": round((first - started) * 1000) if first else None,
            "first_to_last_ms": round((last - first) * 1000) if first and last else None,
            "total_ms": round((ended - started) * 1000), "deltas": deltas, "tokens": tokens}


def warm():
    req = urllib.request.Request(URL + "/v1/chat/completions",
                                 data=json.dumps(payload(1, False)).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=3600) as resp:
        doc = json.loads(resp.read().decode())
    return (doc.get("usage") or {}).get("completion_tokens")


def run_n(n, stream):
    with concurrent.futures.ThreadPoolExecutor(max_workers=n) as pool:
        futures = [pool.submit(once, stream) for _ in range(n)]
        results = [f.result() for f in futures]
    starts = [r["started"] for r in results]
    ends = [r["ended"] for r in results]
    wall_ms = (max(ends) - min(starts)) * 1000.0
    tokens_total = sum(r.get("tokens") or 0 for r in results)
    entry = {"n": n, "stream": stream, "wall_ms": round(wall_ms), "tokens_total": tokens_total,
             "per_request": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
                             for r in results]}
    if stream:
        ttfts = [r["ttft_ms"] for r in results if r["ttft_ms"] is not None]
        ttft_max = max(ttfts) if ttfts else None
        firsts = [r["first"] for r in results if r.get("first")]
        lasts = [r["last"] for r in results if r.get("last")]
        entry["ttft_ms"] = [r["ttft_ms"] for r in results]
        entry["ttft_max_ms"] = ttft_max
        if ttft_max is not None and wall_ms > ttft_max:
            entry["agg_decode_tps_wall"] = round((tokens_total - n) * 1000.0 / (wall_ms - ttft_max), 2)
        if firsts and lasts:
            span_ms = (max(lasts) - min(firsts)) * 1000.0
            entry["decode_span_ms"] = round(span_ms)
            if span_ms > 0:
                entry["agg_decode_tps_span"] = round((tokens_total - n) * 1000.0 / span_ms, 2)
    else:
        entry["total_ms"] = [r["total_ms"] for r in results]
        entry["agg_tps"] = round(tokens_total * 1000.0 / max(wall_ms, 1.0), 2)
    return entry


result = {"url": URL, "prompt": "2k", "tokens": TOKENS, "cases": {}}
result["warmup_completion_tokens"] = warm()
for n in (1, 2, 4):
    case = run_n(n, True)
    result["cases"][f"stream_n{n}"] = case
    print("conc", f"stream_n{n}", json.dumps(case)[:240], flush=True)
for n in (1, 2, 4):
    case = run_n(n, False)
    result["cases"][f"plain_n{n}"] = case
    print("conc", f"plain_n{n}", json.dumps(case)[:240], flush=True)
with open(OUT, "w") as fh:
    json.dump(result, fh, indent=1)
print("written", OUT)
