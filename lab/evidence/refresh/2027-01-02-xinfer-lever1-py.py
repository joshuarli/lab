#!/usr/bin/env python3
"""Stock-MLX decode arms (same-window control for the lever 1 A/B).

whole_serial : model(tok) -> mx.eval(logits) -> argmax read per step
whole_pipe   : GenerationBatch-style 2-in-flight async_eval pipeline

usage: python probe.py MODEL_DIR OFFSET STEPS
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

MODEL = Path(sys.argv[1])
OFFSET = int(sys.argv[2])
STEPS = int(sys.argv[3])
VENDOR = Path(os.environ["XINFER_OMLX_VENDOR"])
sys.path.insert(0, str(VENDOR))

import importlib  # noqa: E402

import mlx.core as mx  # noqa: E402
import mlx.nn as nn  # noqa: E402
import mlx_vlm  # noqa: E402
import mlx_vlm.models  # noqa: E402
from mlx_vlm.models.activations import swiglu  # noqa: E402

mlx_vlm.__path__.insert(0, str(VENDOR / "mlx_vlm"))
mlx_vlm.models.__path__.insert(0, str(VENDOR / "mlx_vlm" / "models"))
importlib.import_module("mlx_vlm.models.activations")
mg = importlib.import_module("mlx_vlm.models.muse_glimmer")
mg_lang = importlib.import_module("mlx_vlm.models.muse_glimmer.language")
from mlx_vlm.models.muse_glimmer.config import ModelConfig  # noqa: E402
from mlx_vlm.models.cache import KVCache, RotatingKVCache  # noqa: E402

VISION_PREFIXES = tuple(
    prefix + component + "."
    for prefix in ("", "model.")
    for component in ("vision_tower", "vision_adapter", "vision_projection", "perception_emb_norm")
)


class TextOnlyGlimmer(nn.Module):
    def __init__(self, config):
        nn.Module.__init__(self)
        self.config = config
        self.model_type = config.model_type
        self.language_model = mg.LanguageModel(config.text_config)


def sanitize_key(key: str):
    if "rotary_emb.inv_freq" in key:
        return None
    if key.startswith("model.language_model."):
        key = "language_model.model." + key[len("model.language_model."):]
    elif key.startswith("model."):
        key = key[len("model."):]
    elif key.startswith("lm_head."):
        key = "language_model." + key
    return key


def emit(name, value):
    print(f"{name} {json.dumps(value)}", flush=True)


def load():
    config = json.loads((MODEL / "config.json").read_text())
    args = ModelConfig.from_dict(config)
    weights = {}
    for shard in sorted(MODEL.glob("*.safetensors")):
        for key, value in mx.load(str(shard)).items():
            if key.startswith(VISION_PREFIXES):
                continue
            target = sanitize_key(key)
            if target is None:
                continue
            weights[target] = value
    model = TextOnlyGlimmer(args)
    quantization = config["quantization"]
    present = set(weights)

    def predicate(path, module):
        override = quantization.get(path)
        if isinstance(override, dict):
            return override
        if path + ".scales" in present:
            return {"bits": quantization["bits"], "group_size": quantization["group_size"],
                    "mode": quantization.get("mode", "affine")}
        return False

    nn.quantize(model, group_size=quantization["group_size"], bits=quantization["bits"],
                mode=quantization.get("mode", "affine"), class_predicate=predicate)
    model.load_weights(list(weights.items()), strict=True)
    mx.eval(model.parameters())
    return model


def make_caches(lm, kv_heads, dim, window):
    caches = lm.make_cache()
    for cache in caches:
        if isinstance(cache, RotatingKVCache):
            cache.keys = mx.zeros((1, kv_heads, window, dim), mx.bfloat16)
            cache.values = mx.zeros((1, kv_heads, window, dim), mx.bfloat16)
            cache.offset = window
            cache._idx = 0
        else:
            cache.keys = mx.zeros((1, kv_heads, OFFSET, dim), mx.bfloat16)
            cache.values = mx.zeros((1, kv_heads, OFFSET, dim), mx.bfloat16)
            cache.offset = OFFSET
    mx.eval([c.keys for c in caches] + [c.values for c in caches])
    return caches


def main():
    model = load()
    lm = model.language_model
    text = lm.model
    args = text.args
    kv_heads, dim = args.num_key_value_heads, args.head_dim
    window = args.sliding_window
    emit("setup", OFFSET)

    # warm kernels
    caches = make_caches(lm, kv_heads, dim, window)
    tok = mx.array([[42]], dtype=mx.int32)
    for _ in range(4):
        logits = lm(tok, cache=caches).logits
        mx.eval(logits)
        pick = mx.argmax(logits[0, -1].astype(mx.float32), axis=-1)
        mx.eval(pick)
        tok = mx.array([[int(pick.item())]], dtype=mx.int32)

    # serial timed steps
    caches = make_caches(lm, kv_heads, dim, window)
    tok = mx.array([[42]], dtype=mx.int32)
    serial = []
    for step in range(STEPS):
        t0 = time.perf_counter()
        logits = lm(tok, cache=caches).logits
        mx.eval(logits)
        pick = mx.argmax(logits[0, -1].astype(mx.float32), axis=-1)
        mx.eval(pick)
        got = int(pick.item())
        t1 = time.perf_counter()
        serial.append((t1 - t0) * 1000)
        emit(f"serial.offset{OFFSET}.step{step}.ms", round(serial[-1], 2))
        tok = mx.array([[got]], dtype=mx.int32)
    emit(f"serial.offset{OFFSET}.ms_per_step", round(sum(serial[1:]) / (STEPS - 1), 2))
    emit(f"serial.offset{OFFSET}.last_token", got)

    # pipelined (one step ahead)
    caches = make_caches(lm, kv_heads, dim, window)
    inputs = mx.array([[42]], dtype=mx.int32)
    prev = None
    pipe = []
    got = 0
    for step in range(STEPS + 1):
        t0 = time.perf_counter()
        out = lm(inputs, cache=caches).logits
        nxt = mx.argmax(out[0, -1].astype(mx.float32), axis=-1).reshape(1, 1)
        mx.async_eval(nxt, out)
        if prev is not None:
            mx.eval(prev)
        t1 = time.perf_counter()
        if prev is not None:
            got = int(prev.item())
        if step >= 1 and step <= STEPS:
            pipe.append((t1 - t0) * 1000)
            emit(f"pipe.offset{OFFSET}.step{step}.ms", round(pipe[-1], 2))
        prev = nxt
        inputs = nxt
    steady = pipe[3:]
    emit(f"pipe.offset{OFFSET}.ms_per_step", round(sum(steady) / len(steady), 2))
    emit(f"pipe.offset{OFFSET}.last_token", got)


if __name__ == "__main__":
    main()
