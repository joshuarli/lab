#!/usr/bin/env python3
"""Stock-MLX PyTorch-free decode family profile (mirrors decop_fam.xsh).

Stages (all on the same process and caches):
  whole_serial : model(tok) -> mx.eval(logits) per token (build/eval/read split)
  whole_pipe   : GenerationBatch-style 2-in-flight async_eval pipeline
  fam.*        : one op family chained across all 52 real layers, one eval
  qmm_raw      : raw mx.quantized_matmul over the 8 projections x 52 layers, one eval per family

usage: python decfam.py MODEL_DIR OFFSET
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

MODEL = Path(sys.argv[1])
OFFSET = int(sys.argv[2])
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
    heads, kv_heads, dim = args.num_attention_heads, args.num_key_value_heads, args.head_dim
    window = args.sliding_window
    hidden = args.hidden_size
    inter = args.intermediate_size
    nl = len(text.layers)
    scale = dim ** -0.5
    dt = mx.bfloat16

    # --- whole serial
    caches = make_caches(lm, kv_heads, dim, window)
    tok = mx.array([[42]], dtype=mx.int32)
    for step in range(7):
        t0 = time.perf_counter()
        logits = lm(tok, cache=caches).logits
        t1 = time.perf_counter()
        mx.eval(logits)
        t2 = time.perf_counter()
        pick = mx.argmax(logits[0, -1].astype(mx.float32), axis=-1)
        mx.eval(pick)
        got = int(pick.item())
        t3 = time.perf_counter()
        tok = mx.array([[got]], dtype=mx.int32)
        if step >= 2:
            emit(f"whole_serial.step{step}.build_ms", round((t1 - t0) * 1000, 2))
            emit(f"whole_serial.step{step}.eval_ms", round((t2 - t1) * 1000, 2))
            emit(f"whole_serial.step{step}.total_ms", round((t3 - t0) * 1000, 2))

    # --- whole pipelined (GenerationBatch style: one step ahead via mx.async_eval)
    caches = make_caches(lm, kv_heads, dim, window)
    inputs = mx.array([[42]], dtype=mx.int32)
    prev = None
    for step in range(9):
        t0 = time.perf_counter()
        out = lm(inputs, cache=caches).logits
        nxt = mx.argmax(out[0, -1].astype(mx.float32), axis=-1).reshape(1, 1)
        mx.async_eval(nxt, out)
        if prev is not None:
            mx.eval(prev)
        now = time.perf_counter()
        if prev is not None and step >= 3:
            emit(f"whole_pipe.step{step}.ms", round((now - t0) * 1000, 2))
        prev = nxt
        inputs = nxt

    # --- family chains across all 52 real layers (one eval), like decop_fam.xsh
    def time_once(fn):
        y = fn()
        mx.eval(y)
        t0 = time.perf_counter()
        y = fn()
        mx.eval(y)
        t1 = time.perf_counter()
        return (t1 - t0) * 1000

    x = mx.zeros((1, hidden), dt)
    xo = mx.zeros((1, heads * dim), dt)
    xdown = mx.zeros((1, inter), dt)
    ones = mx.ones((hidden,), mx.float32)
    mx.eval(x, xo, xdown, ones)

    def qmm_family(attr_path, inp, out_dim):
        def run():
            acc = mx.zeros((1, out_dim), dt)
            for layer in text.layers:
                mod = layer
                for part in attr_path.split("."):
                    mod = getattr(mod, part)
                acc = acc + mod(inp[:, None, :])[:, 0, :]
            return acc
        return run

    for name, path, inp, out_dim in (
        ("q_proj", "self_attn.q_proj", x, heads * dim),
        ("k_proj", "self_attn.k_proj", x, kv_heads * dim),
        ("v_proj", "self_attn.v_proj", x, kv_heads * dim),
        ("gate_proj", "self_attn.gate_proj", x, heads * dim),
        ("o_proj", "self_attn.o_proj", xo, hidden),
        ("up_proj", "mlp.up_proj", x, inter),
        ("gate_mlp", "mlp.gate_proj", x, inter),
        ("down_proj", "mlp.down_proj", xdown, hidden),
    ):
        ms = time_once(qmm_family(path, inp, out_dim))
        emit(f"fam.{name}_layer_ms", round(ms / nl, 4))

    lm_head = lm.lm_head
    ms = time_once(lambda: lm_head(x[:, None, :]))
    emit("fam.lm_head_ms", round(ms, 3))

    # raw 2D quantized_matmul (what xinfer calls): q/o/up/gate/down/lm_head across layers
    def raw2d(attr_path, inp, out_dim):
        mods = []
        for layer in text.layers:
            mod = layer
            for part in attr_path.split("."):
                mod = getattr(mod, part)
            mods.append(mod)

        def run():
            acc = mx.zeros((1, out_dim), dt)
            for mod in mods:
                y = mx.quantized_matmul(inp, mod.weight, mod.scales, mod.biases, transpose=True,
                                        group_size=mod.group_size, bits=mod.bits, mode=mod.mode)
                acc = acc + y
            return acc
        return run

    for name, path, inp, out_dim in (
        ("q_proj_2d", "self_attn.q_proj", x, heads * dim),
        ("o_proj_2d", "self_attn.o_proj", xo, hidden),
        ("up_2d", "mlp.up_proj", x, inter),
        ("down_2d", "mlp.down_proj", xdown, hidden),
    ):
        ms = time_once(raw2d(path, inp, out_dim))
        emit(f"fam.{name}_layer_ms", round(ms / nl, 4))

    ms = time_once(lambda: mx.quantized_matmul(x, lm_head.weight, lm_head.scales, lm_head.biases,
                                               transpose=True, group_size=lm_head.group_size,
                                               bits=lm_head.bits, mode=lm_head.mode))
    emit("fam.lm_head_2d_ms", round(ms, 3))

    # centered norm chain (52)
    def norm_chain():
        h = text.layers[0].input_layernorm(x)
        for layer in text.layers:
            h = layer.input_layernorm(h)
        return h

    h0 = mx.zeros((1, hidden), dt)
    mx.eval(h0)

    def norm_chain2():
        h = h0
        for layer in text.layers:
            h = layer.input_layernorm(h)
        return h

    emit("fam.centered_norm_layer_ms", round(time_once(norm_chain2) / nl, 4))

    # prepare_mlp_input (compiled fused: two centered norms + residual) / finish_mlp
    resid = mx.zeros((1, hidden), dt)
    attn_out = mx.zeros((1, hidden), dt)
    mx.eval(resid, attn_out)

    def prep_chain():
        h = resid
        for layer in text.layers:
            h, m = mg_lang._prepare_mlp_input(
                h, attn_out, layer.post_attention_layernorm.weight,
                layer.pre_feedforward_layernorm.weight,
                layer.post_attention_layernorm.eps, layer.pre_feedforward_layernorm.eps)
        return h

    emit("fam.prepare_mlp_input_layer_ms", round(time_once(prep_chain) / nl, 4))

    def finish_chain():
        h = resid
        for layer in text.layers:
            h = mg_lang._finish_mlp(h, attn_out, layer.post_feedforward_layernorm.weight,
                                    layer.post_feedforward_layernorm.eps)
        return h

    emit("fam.finish_mlp_layer_ms", round(time_once(finish_chain) / nl, 4))

    # qk norms using mx.fast.rms_norm (oMLX qk_norm)
    q3 = mx.zeros((1, 1, heads, dim), dt)
    mx.eval(q3)

    def qk_chain():
        y = q3
        for _ in text.layers:
            y = mx.fast.rms_norm(y, None, args.rms_norm_eps)
        return y

    emit("fam.rms_norm_q_layer_ms", round(time_once(qk_chain) / nl, 4))

    # sliding window sdpa (39) / full (13)
    q4s = mx.zeros((1, heads, 1, dim), dt)
    k4s = mx.zeros((1, kv_heads, window, dim), dt)
    v4s = mx.zeros((1, kv_heads, window, dim), dt)
    mx.eval(q4s, k4s, v4s)
    c0 = mx.fast.scaled_dot_product_attention(q4s, k4s, v4s, scale=scale, mask="causal", window_size=window)
    mx.eval(c0)

    def sdpa_s():
        acc = c0
        for _ in range(39):
            acc = acc + mx.fast.scaled_dot_product_attention(q4s, k4s, v4s, scale=scale, mask="causal", window_size=window)
        return acc

    emit("fam.sdpa_sliding_layer_ms", round(time_once(sdpa_s) / 39.0, 4))

    q4f = mx.zeros((1, heads, 1, dim), dt)
    k4f = mx.zeros((1, kv_heads, OFFSET, dim), dt)
    v4f = mx.zeros((1, kv_heads, OFFSET, dim), dt)
    mx.eval(q4f, k4f, v4f)
    f0 = mx.fast.scaled_dot_product_attention(q4f, k4f, v4f, scale=scale, mask=None)
    mx.eval(f0)

    def sdpa_f():
        acc = f0
        for _ in range(13):
            acc = acc + mx.fast.scaled_dot_product_attention(q4f, k4f, v4f, scale=scale, mask=None)
        return acc

    emit("fam.sdpa_full_layer_ms", round(time_once(sdpa_f) / 13.0, 4))

    # sliding concat + transpose + slice (39)
    old_k = mx.zeros((1, kv_heads, window, dim), dt)
    old_v = mx.zeros((1, kv_heads, window, dim), dt)
    new_k = mx.zeros((1, kv_heads, 1, dim), dt)
    mx.eval(old_k, old_v, new_k)
    cat0 = mx.concatenate([old_k, new_k], axis=2)
    mx.eval(cat0)

    def cat_s():
        acc = cat0
        for _ in range(39):
            acc = acc + mx.concatenate([old_k, new_k], axis=2)
        return acc

    emit("fam.concat_k_ms", round(time_once(cat_s) / 39.0, 4))

    kt0 = old_k.transpose(0, 2, 1, 3)
    mx.eval(kt0)

    def trans_s():
        acc = kt0
        for _ in range(39):
            acc = acc + old_k.transpose(0, 2, 1, 3)
        return acc

    emit("fam.transpose_k_ms", round(time_once(trans_s) / 39.0, 4))

    sl0 = old_k[..., 1 : window + 1, :]
    mx.eval(sl0)

    # in-place store on a preallocated KVCache buffer (what oMLX/stock does)
    kbuf = mx.zeros((1, kv_heads, OFFSET + 256, dim), dt)
    vbuf = mx.zeros((1, kv_heads, OFFSET + 256, dim), dt)
    mx.eval(kbuf, vbuf)

    def store_chain():
        k = kbuf
        for i in range(13):
            k[..., OFFSET : OFFSET + 1, :] = new_k
        return k

    emit("fam.kv_store_full_layer_ms", round(time_once(store_chain) / 13.0, 4))

    rkbuf = mx.zeros((1, kv_heads, window, dim), dt)
    rvbuf = mx.zeros((1, kv_heads, window, dim), dt)
    mx.eval(rkbuf, rvbuf)

    def rot_chain():
        k = rkbuf
        for i in range(39):
            k[..., (i % 64) : (i % 64) + 1, :] = new_k
        return k

    emit("fam.kv_store_rotating_layer_ms", round(time_once(rot_chain) / 39.0, 4))
    sl0 = mx.zeros((1, kv_heads, window, dim), dt)
    mx.eval(sl0)

    def slice_chain():
        acc = sl0
        for _ in range(39):
            acc = acc + cat0[..., 1 : window + 1, :]
        return acc

    emit("fam.slice_k_ms", round(time_once(slice_chain) / 39.0, 4))

    # qk_scale (3 ops) chain
    qs = q3.astype(mx.float32) * args.qk_scale_factor
    qs = qs.astype(dt)
    mx.eval(qs)

    def scale_chain():
        y = qs
        for _ in text.layers:
            y = (y.astype(mx.float32) * args.qk_scale_factor).astype(dt)
        return y

    emit("fam.qk_scale_layer_ms", round(time_once(scale_chain) / nl, 4))

    # rope over [1,32,1,128] (oMLX transposes to head-first then RoPE)
    q_t = mx.zeros((1, heads, 1, dim), dt)
    mx.eval(q_t)
    rope0 = text.layers[0].self_attn.rope
    r0 = rope0(q_t, offset=OFFSET)
    mx.eval(r0)

    def rope_chain():
        y = r0
        for _ in text.layers:
            y = rope0(y, offset=OFFSET)
        return y

    emit("fam.rope_q_layer_ms", round(time_once(rope_chain) / nl, 4))

    # gate sigmoid mul / swiglu chains
    g0 = mx.zeros((1, heads * dim), dt)
    mx.eval(g0)

    def gate_chain():
        y = g0
        for _ in text.layers:
            y = y * mx.sigmoid(y)
        return y

    emit("fam.gate_sigmoid_mul_layer_ms", round(time_once(gate_chain) / nl, 4))

    gm0 = mx.zeros((1, inter), dt)
    up0 = mx.zeros((1, inter), dt)
    mx.eval(gm0, up0)

    def swiglu_chain():
        y = gm0
        for _ in text.layers:
            y = swiglu(y, up0)
        return y

    emit("fam.swiglu_layer_ms", round(time_once(swiglu_chain) / nl, 4))

    # final norm / softcap / logsumexp / argmax
    fin = text.norm(x[:, None, :])[:, 0, :]
    mx.eval(fin)
    emit("fam.final_norm_ms", round(time_once(lambda: text.norm(x[:, None, :])), 3))
    lr = mx.zeros((1, 202048), dt)
    mx.eval(lr)

    def softcap():
        s = lr * lm.output_multiplier
        return mx.tanh(s / lm.final_logit_softcapping) * lm.final_logit_softcapping

    sg = softcap()
    mx.eval(sg)
    emit("fam.softcap_ms", round(time_once(softcap), 3))
    emit("fam.logsumexp_ms", round(time_once(lambda: mx.logsumexp(sg, axis=-1, keepdims=True)), 3))
    emit("fam.argmax_ms", round(time_once(lambda: mx.argmax(sg, axis=-1)), 3))


if __name__ == "__main__":
    main()
