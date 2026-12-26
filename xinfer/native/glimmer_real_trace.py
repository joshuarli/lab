#!/usr/bin/env python3
"""Pinned donor trace and trace comparison for the BF16 exactness check (manual only).

usage: glimmer_real_trace.py trace OUT [MODEL] [TOKENS_JSON]
       glimmer_real_trace.py compare DONOR_TRACE CANDIDATE_TRACE

The trace records the last row of embedding, layer0/layer1 intermediates, the
final norm and logits for the given token list with the vendored oMLX
muse_glimmer model on the default device. compare prints per-key max
difference, equality count and length for every shared key.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def trace(out: Path, model_dir: Path, tokens_path: Path) -> None:
    sys.path.insert(0, str(ROOT / "xinfer/native"))
    import glimmer_real_reference as ref
    import mlx.core as mx
    from mlx_vlm.models.activations import swiglu
    from mlx_vlm.models.base import create_attention_mask
    from mlx_vlm.models.muse_glimmer.language import _finish_mlp, _prepare_mlp_input

    ref.verify_vendor()
    model, _, _ = ref.load(model_dir)
    lm = model.language_model
    text = lm.model
    ids = json.loads(tokens_path.read_text())
    x = mx.array([ids], dtype=mx.int32)
    out_data = {}
    h = text.embed_norm(text.embed_tokens(x))
    mx.eval(h)
    full_mask = create_attention_mask(h, None)
    sliding_mask = create_attention_mask(h, None, window_size=text.sliding_window)
    out_data["embedding"] = h[0, -1].astype(mx.float32).tolist()
    for li, layer in enumerate(text.layers):
        attn_in = layer.input_layernorm(h)
        mask = sliding_mask if layer.is_sliding else full_mask
        attn_out = layer.self_attn(attn_in, mask=mask, cache=None)
        residual, mlp_input = _prepare_mlp_input(
            h, attn_out, layer.post_attention_layernorm.weight, layer.pre_feedforward_layernorm.weight,
            layer.post_attention_layernorm.eps, layer.pre_feedforward_layernorm.eps)
        gate = layer.mlp.gate_proj(mlp_input)
        up = layer.mlp.up_proj(mlp_input)
        swiglu_out = swiglu(gate, up)
        mlp_out = layer.mlp.down_proj(swiglu_out)
        h = _finish_mlp(residual, mlp_out, layer.post_feedforward_layernorm.weight,
                        layer.post_feedforward_layernorm.eps)
        if li < 2:
            mx.eval(attn_in, attn_out, residual, swiglu_out, mlp_out, h)
            a = layer.self_attn
            q = a.q_proj(attn_in).reshape(1, len(ids), a.n_heads, a.head_dim)
            k = a.k_proj(attn_in).reshape(1, len(ids), a.n_kv_heads, a.head_dim)
            v = a.v_proj(attn_in).reshape(1, len(ids), a.n_kv_heads, a.head_dim)
            q = a.qk_norm(q)
            q = (q.astype(mx.float32) * a.qk_scale_factor).astype(q.dtype).transpose(0, 2, 1, 3)
            k = a.qk_norm(k).transpose(0, 2, 1, 3)
            v = v.transpose(0, 2, 1, 3)
            if a.use_rope:
                q = a.rope(q, offset=0)
                k = a.rope(k, offset=0)
            mx.eval(q, k, v)
            out_data[f"layer{li}.q"] = q[0, :, -1].astype(mx.float32).reshape(-1).tolist()
            out_data[f"layer{li}.k"] = k[0, :, -1].astype(mx.float32).reshape(-1).tolist()
            out_data[f"layer{li}.v"] = v[0, :, -1].astype(mx.float32).reshape(-1).tolist()
            out_data[f"layer{li}.attn"] = attn_out[0, -1].astype(mx.float32).tolist()
            out_data[f"layer{li}.post_attn"] = residual[0, -1].astype(mx.float32).tolist()
            out_data[f"layer{li}.swiglu"] = swiglu_out[0, -1].astype(mx.float32).tolist()
            out_data[f"layer{li}.mlp"] = mlp_out[0, -1].astype(mx.float32).tolist()
            out_data[f"layer{li}.out"] = h[0, -1].astype(mx.float32).tolist()
    final_norm = text.norm(h)
    logits = lm.lm_head(final_norm) * lm.output_multiplier
    logits = mx.tanh(logits / lm.final_logit_softcapping) * lm.final_logit_softcapping
    mx.eval(final_norm, logits)
    out_data["final_norm"] = final_norm[0, -1].astype(mx.float32).tolist()
    out_data["logits"] = logits[0, -1].astype(mx.float32).tolist()
    out.write_text(json.dumps(out_data))
    print(f"wrote {out} keys={len(out_data)}")


def compare(donor_path: Path, candidate_path: Path) -> int:
    donor = json.loads(donor_path.read_text())
    candidate = json.loads(candidate_path.read_text())
    failures = 0
    for key in sorted(donor):
        if key not in candidate:
            print(f"MISSING {key}")
            failures += 1
            continue
        left, right = donor[key], candidate[key]
        if len(left) != len(right):
            print(f"LENGTH {key} {len(left)} != {len(right)}")
            failures += 1
            continue
        diffs = [abs(a - b) for a, b in zip(left, right)]
        worst = max(diffs)
        equal = sum(1 for d in diffs if d == 0.0)
        print(f"{key:22s} max={worst:.6f} eq={equal}/{len(diffs)}")
        if worst != 0.0:
            failures += 1
    print(f"trace-compare: {failures} keys differ")
    return 1 if failures else 0


def main() -> int:
    match sys.argv[1:]:
        case ["trace", out]:
            model = ROOT / ".work/tmp/x6/model"
            tokens = ROOT / ".work/tmp/x6/hi_ids.json"
            trace(Path(out), model, tokens)
            return 0
        case ["trace", out, model, tokens]:
            trace(Path(out), Path(model), Path(tokens))
            return 0
        case ["compare", donor, candidate]:
            return compare(Path(donor), Path(candidate))
        case _:
            print(__doc__)
            return 2


if __name__ == "__main__":
    raise SystemExit(main())
