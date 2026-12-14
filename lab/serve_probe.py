"""Serving probe for a running oMLX server: fresh prefill, cached follow-up and decode at N concurrent lanes.

Each lane gets a distinct slice of oMLX's own Python source, so lanes never share a prefix. A lane sends a fresh
request (prefill-dominated), a cached follow-up, and a code-writing request (decode-dominated). Thinking is off so
that token counts are comparable across settings. Results print as one JSON object per request; the exit status is 1
if any lane failed.

    python3 lab/serve_probe.py MODEL_ID --lanes 1 2 3 4 --tokens 8000 28000
"""

import argparse
import concurrent.futures
import json
import os
import pathlib
import sys
import time
import urllib.request

OMLX_LIBS = (
    pathlib.Path.home() / ".omlx" / "current" / "lib",
    pathlib.Path("/opt/homebrew/opt/omlx/libexec/lib"),
)
CHARS_PER_TOKEN = 3.4
CODE_PROMPT = ("Write a complete, well-structured Python module implementing an LRU cache with TTL expiry, a thread-safe "
               "wrapper, and pytest tests for both. Output only code.")


def corpus() -> str:
    roots = [root for lib in OMLX_LIBS for root in sorted(lib.glob("python3.*/site-packages/omlx"))]
    if not roots:
        raise SystemExit(f"serve_probe.py: no omlx package under {[str(p) for p in OMLX_LIBS]}")
    return "".join(f"\n\n### {path.relative_to(roots[0])}\n" + path.read_text(encoding="utf-8")
                   for path in sorted(roots[0].rglob("*.py")))


def stream(url: str, model: str, messages: list[dict], max_tokens: int, kwargs: dict) -> dict:
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 1.0, "top_p": 0.95,
            "top_k": 20, "stream": True, "stream_options": {"include_usage": True}, "chat_template_kwargs": kwargs}
    request = urllib.request.Request(url + "/chat/completions", data=json.dumps(body).encode(), method="POST",
                                     headers={"content-type": "application/json"})
    start = time.monotonic()
    first = None
    text, usage = [], {}
    with urllib.request.urlopen(request, timeout=1800) as response:
        for raw in response:
            line = raw.decode().strip()
            if not line.startswith("data: ") or line == "data: [DONE]":
                continue
            chunk = json.loads(line[6:])
            usage = chunk.get("usage") or usage
            for choice in chunk.get("choices") or ():
                delta = choice.get("delta") or {}
                piece = delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning")
                if piece:
                    first = first if first is not None else time.monotonic()
                    text.append(delta.get("content") or "")
    end = time.monotonic()
    if first is None or not usage:
        raise RuntimeError(f"stream returned no content or usage: {usage}")
    generated = usage["completion_tokens"]
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
    return {"prompt_tokens": usage["prompt_tokens"], "cached_tokens": cached, "generated_tokens": generated,
            "ttft_s": round(first - start, 2), "prefill_tok_s": round(usage["prompt_tokens"] / (first - start), 1),
            "decode_tok_s": round((generated - 1) / (end - first), 1) if end > first and generated > 1 else None,
            "wall_s": round(end - start, 2), "text": "".join(text)}


def lane(url: str, model: str, context: str, kwargs: dict, decode_tokens: int) -> list[dict]:
    messages = [{"role": "user", "content": "Read this source, then explain in about 200 words how its main parts fit together.\n" + context}]
    fresh = stream(url, model, messages, 256, kwargs)
    messages += [{"role": "assistant", "content": fresh.pop("text")},
                 {"role": "user", "content": "Name three concrete improvements to that code in about 100 words."}]
    followup = stream(url, model, messages, 160, kwargs)
    followup.pop("text")
    code = stream(url, model, [{"role": "user", "content": CODE_PROMPT}], decode_tokens, kwargs)
    code.pop("text")
    return [dict(fresh, kind="fresh"), dict(followup, kind="cached-followup"), dict(code, kind="code-decode")]


def positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", help="oMLX model id")
    parser.add_argument("--url", default="http://127.0.0.1:8000/v1", help="OpenAI-compatible base URL")
    parser.add_argument("--lanes", type=positive, nargs="+", default=[1, 2], help="concurrent lanes per batch")
    parser.add_argument("--tokens", type=positive, nargs="+", default=[8000, 28000], help="fresh prompt sizes in tokens")
    parser.add_argument("--decode-tokens", type=positive, default=768, help="tokens for the code-writing request")
    parser.add_argument("--label", default="", help="label copied into every output row")
    args = parser.parse_args()
    text = corpus()
    if int(max(args.tokens) * CHARS_PER_TOKEN) > len(text):
        parser.error(f"--tokens exceeds the corpus, about {int(len(text) / CHARS_PER_TOKEN)} tokens")
    kwargs = {"enable_thinking": False}
    offset = 0
    failed_total = 0
    for lanes in args.lanes:
        for tokens in args.tokens:
            chars = int(tokens * CHARS_PER_TOKEN)
            contexts = []
            for _ in range(lanes):
                if offset + chars > len(text):
                    offset = 0
                contexts.append(text[offset:offset + chars])
                offset += chars
            started = time.monotonic()
            failed = 0
            with concurrent.futures.ThreadPoolExecutor(max_workers=lanes) as pool:
                futures = {pool.submit(lane, args.url, args.model, c, kwargs, args.decode_tokens): i
                           for i, c in enumerate(contexts)}
                for future in concurrent.futures.as_completed(futures):
                    base = {"label": args.label, "lanes": lanes, "lane": futures[future] + 1, "size": tokens}
                    try:
                        rows = future.result()
                    except (OSError, RuntimeError, ValueError) as exc:
                        failed += 1
                        print(json.dumps(base | {"error": str(exc)}), flush=True)
                        continue
                    lane_s = round(time.monotonic() - started, 1)
                    for row in rows:
                        print(json.dumps(row | base | {"lane_done_s": lane_s}), flush=True)
            print(json.dumps({"label": args.label, "lanes": lanes, "size": tokens, "failed_lanes": failed,
                              "batch_s": round(time.monotonic() - started, 1)}), flush=True)
            failed_total += failed
    return 1 if failed_total else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        sys.stdout.flush()
        os._exit(130)
