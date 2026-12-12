"""Serving probe for a running oMLX server: fresh prefill, cached follow-up and decode at N concurrent lanes.

Each lane gets a distinct slice of oMLX's own Python source, so lanes never share a prefix. A lane sends a fresh
request (prefill-dominated), a cached follow-up, and a code-writing request (decode-dominated). Thinking is off so
that token counts are comparable across settings. Results print as one JSON object per request.

    python3 lab/serve_probe.py MODEL_ID --lanes 1 2 3 4 --tokens 8000 28000
"""

import argparse
import concurrent.futures
import json
import pathlib
import time
import urllib.request

CORPUS_ROOT = pathlib.Path("/opt/homebrew/opt/omlx/libexec/lib/python3.11/site-packages/omlx")
CHARS_PER_TOKEN = 3.4
CODE_PROMPT = ("Write a complete, well-structured Python module implementing an LRU cache with TTL expiry, a thread-safe "
               "wrapper, and pytest tests for both. Output only code.")


def corpus() -> str:
    return "".join(f"\n\n### {path.relative_to(CORPUS_ROOT)}\n" + path.read_text(encoding="utf-8")
                   for path in sorted(CORPUS_ROOT.rglob("*.py")))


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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("model")
    parser.add_argument("--url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--lanes", type=int, nargs="+", default=[1, 2])
    parser.add_argument("--tokens", type=int, nargs="+", default=[8000, 28000])
    parser.add_argument("--decode-tokens", type=int, default=768)
    parser.add_argument("--label", default="")
    args = parser.parse_args()
    text = corpus()
    kwargs = {"enable_thinking": False}
    offset = 0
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
            with concurrent.futures.ThreadPoolExecutor(max_workers=lanes) as pool:
                results = list(pool.map(lambda c: lane(args.url, args.model, c, kwargs, args.decode_tokens), contexts))
            batch = round(time.monotonic() - started, 1)
            for index, rows in enumerate(results):
                for row in rows:
                    print(json.dumps(dict(row, label=args.label, lanes=lanes, lane=index + 1, size=tokens, batch_s=batch)), flush=True)


if __name__ == "__main__":
    main()
