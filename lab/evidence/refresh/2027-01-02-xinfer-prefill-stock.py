#!/usr/bin/env python3
"""Stock-MLX prefill chunk timing at the same (context offset, M rows) shapes as the xinfer
prefill probe, on the pinned checkpoint with the vendored mlx_vlm model (the reference arm).

usage: python probe.py MODEL_DIR META_DIR OUT_JSON [REPS]

For each context offset in {1024, 4096, 8192}: prefill `offset` tokens in 512-token chunks into a
fresh cache (timed: stock prefill tok/s), snapshot the cache, then for each M time one
`language(ids[offset:offset+M])` chunk + eval of logits and cache state. Also times the final
norm + lm_head alone on 1/64/256 rows (stock computes it for every row of a chunk).
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

MODEL = Path(sys.argv[1])
META = Path(sys.argv[2])
OUT = Path(sys.argv[3])
REPS = int(sys.argv[4]) if len(sys.argv) > 4 else 2
VENDOR = Path(os.environ["XINFER_OMLX_VENDOR"])
sys.path.insert(0, str(VENDOR))

os.chdir(Path(__file__).resolve().parents[3])
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "xinfer" / "native"))
import glimmer_real_reference as reference  # noqa: E402
import mlx.core as mx  # noqa: E402


def snapshot(cache):
    return [(c.keys, c.values, c.offset, getattr(c, "_idx", None)) for c in cache]


def restore(cache, snap):
    for c, (k, v, off, idx) in zip(cache, snap):
        c.keys, c.values, c.offset = k, v, off
        if idx is not None:
            c._idx = idx


def main() -> None:
    from transformers import AutoTokenizer

    mx.set_cache_limit(2 * 1024 ** 3)
    tok = AutoTokenizer.from_pretrained(str(META), local_files_only=True)
    filler = " The quick brown fox jumps over the lazy dog 0123456789."
    ids = list(tok.encode("Read this and reply with the last word:\n" + filler * 700,
                          add_special_tokens=False))
    reference.verify_vendor()
    model, _load_s, _n = reference.load(MODEL)
    language = model.language_model
    result = {"prompt_tokens": len(ids), "cases": {}}
    offsets = tuple(int(x) for x in os.environ.get("STOCK_OFFSETS", "1024,4096,8192").split(","))
    for offset in offsets:
        cache = language.make_cache()
        started = time.perf_counter()
        for start in range(0, offset, 512):
            logits = language(mx.array([ids[start:start + 512]], dtype=mx.int32), cache=cache).logits
            mx.eval(logits)
            mx.eval([c.state for c in cache])
        prefill_s = time.perf_counter() - started
        result["cases"][f"prefill512.offset{offset}"] = {
            "ms": round(prefill_s * 1000), "tok_per_s": round(offset / prefill_s, 1)}
        snap = snapshot(cache)
        if "STOCK_ROWS" in os.environ:
            ms = [int(x) for x in os.environ["STOCK_ROWS"].split(",")]
        else:
            ms = [32, 64, 128, 256, 512] if offset == 1024 else [64, 128, 256]
        for m in ms:
            restore(cache, snap)
            x = mx.array([ids[offset:offset + m]], dtype=mx.int32)
            def run():
                lg = language(x, cache=cache).logits
                mx.eval(lg)
                mx.eval([c.state for c in cache])
            run()
            best = None
            for _ in range(REPS):
                restore(cache, snap)
                t0 = time.perf_counter()
                run()
                dt = (time.perf_counter() - t0) * 1000
                best = dt if best is None else min(best, dt)
            result["cases"][f"chunk.offset{offset}.m{m}"] = {"ms": round(best, 1),
                                                             "ms_per_tok": round(best / m, 2)}
            restore(cache, snap)
            print(offset, m, round(best), flush=True)
        OUT.write_text(json.dumps(result, indent=1) + "\n")
    # lm_head / final-norm timing on M rows (stock computes logits for all rows of a chunk)
    if os.environ.get("STOCK_SKIP_HEAD"):
        result["peak_bytes"] = mx.get_peak_memory()
        OUT.write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps(result["cases"], indent=1))
        return
    hidden_size = language.config.hidden_size
    for m in (1, 64, 256):
        h = mx.zeros((1, m, hidden_size), dtype=mx.bfloat16)
        def head():
            normed = language.model.norm(h)
            lg = language.lm_head(normed)
            mx.eval(lg)
        head()
        best = None
        for _ in range(3):
            t0 = time.perf_counter()
            head()
            dt = (time.perf_counter() - t0) * 1000
            best = dt if best is None else min(best, dt)
        result["cases"][f"head.m{m}"] = {"ms": round(best, 1)}
    result["peak_bytes"] = mx.get_peak_memory()
    OUT.write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result["cases"], indent=1))


if __name__ == "__main__":
    main()
