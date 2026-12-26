#!/usr/bin/env python3
"""Pinned donor trace and trace comparison for the BF16 exactness check (manual only).

usage: glimmer_real_trace.py donor OUT [MODEL] [META]
       glimmer_real_trace.py compare DONOR_TRACE CANDIDATE_TRACE

donor renders the pinned `hi` prompt from xinfer/fixtures/glimmer-real-cases.json and
writes the token ids next to OUT as ids.json, then records the last-token row of the
embedding, layer0/layer1 projections and intermediates, the final norm and logits with
the vendored oMLX muse_glimmer model on the default device. The XSH candidate trace is
produced by xinfer/native/glimmer_real_trace.xsh from the same ids.json. compare prints
per-key max difference, equality count and length for every key in the donor trace.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "xinfer/native"))


def hi_tokens(meta: Path) -> list[int]:
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(str(meta), local_files_only=True)
    fixture = json.loads((ROOT / "xinfer/fixtures/glimmer-real-cases.json").read_text())
    case = next(c for c in fixture["cases"] if c["name"] == "hi")
    body = json.loads(case["body"])
    kwargs = dict(tokenize=False, add_generation_prompt=True, current_date=fixture["current_date"])
    kwargs.update(body.get("chat_template_kwargs") or {})
    ids = list(tok.encode(tok.apply_chat_template(body["messages"], **kwargs), add_special_tokens=False))
    if case.get("forced_suffix") is not None:
        ids += list(tok.encode(case["forced_suffix"], add_special_tokens=False))
    return ids


def donor(out: Path, model_dir: Path, meta: Path) -> None:
    import glimmer_real_reference as ref
    import mlx.core as mx
    from mlx_vlm.models.activations import swiglu
    from mlx_vlm.models.base import create_attention_mask
    from mlx_vlm.models.muse_glimmer.language import _finish_mlp, _prepare_mlp_input

    ref.verify_vendor()
    model, _, _ = ref.load(model_dir)
    lm = model.language_model
    text = lm.model
    ids = hi_tokens(meta)
    out.parent.mkdir(parents=True, exist_ok=True)
    (out.parent / "ids.json").write_text(json.dumps(ids))
    x = mx.array([ids], dtype=mx.int32)
    data = {}
    h = text.embed_norm(text.embed_tokens(x))
    mx.eval(h)
    full_mask = create_attention_mask(h, None)
    sliding_mask = create_attention_mask(h, None, window_size=text.sliding_window)
    data["embedding"] = h[0, -1].astype(mx.float32).tolist()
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
            data[f"layer{li}.q"] = q[0, :, -1].astype(mx.float32).reshape(-1).tolist()
            data[f"layer{li}.k"] = k[0, :, -1].astype(mx.float32).reshape(-1).tolist()
            data[f"layer{li}.v"] = v[0, :, -1].astype(mx.float32).reshape(-1).tolist()
            data[f"layer{li}.attn"] = attn_out[0, -1].astype(mx.float32).tolist()
            data[f"layer{li}.post_attn"] = residual[0, -1].astype(mx.float32).tolist()
            data[f"layer{li}.swiglu"] = swiglu_out[0, -1].astype(mx.float32).tolist()
            data[f"layer{li}.mlp"] = mlp_out[0, -1].astype(mx.float32).tolist()
            data[f"layer{li}.out"] = h[0, -1].astype(mx.float32).tolist()
    final_norm = text.norm(h)
    logits = lm.lm_head(final_norm) * lm.output_multiplier
    logits = mx.tanh(logits / lm.final_logit_softcapping) * lm.final_logit_softcapping
    mx.eval(final_norm, logits)
    data["final_norm"] = final_norm[0, -1].astype(mx.float32).tolist()
    data["logits"] = logits[0, -1].astype(mx.float32).tolist()
    out.write_text(json.dumps(data))
    print(f"wrote {out} keys={len(data)} tokens={len(ids)} ids={out.parent / 'ids.json'}")


def compare(donor_path: Path, candidate_path: Path) -> int:
    donor_data = json.loads(donor_path.read_text())
    candidate = json.loads(candidate_path.read_text())
    failures = 0
    for key in sorted(donor_data):
        if key not in candidate:
            print(f"MISSING {key}")
            failures += 1
            continue
        left, right = donor_data[key], candidate[key]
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
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    if args[0] == "donor" and len(args) in (2, 3, 4):
        model = Path(args[2]) if len(args) > 2 else ROOT / ".work/tmp/x6/model"
        meta = Path(args[3]) if len(args) > 3 else ROOT / ".work/tmp/x6/hf"
        donor(Path(args[1]), model, meta)
        return 0
    if args[0] == "compare" and len(args) == 3:
        return compare(Path(args[1]), Path(args[2]))
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
