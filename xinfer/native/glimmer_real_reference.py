#!/usr/bin/env python3
"""Pinned oMLX Muse Glimmer reference receipts (offline oracle only, never candidate code).

Loads the pinned checkpoint with the oMLX 0.8.8 vendored mlx_vlm muse_glimmer
language model (omlx @ 5a4b22628d5b209bab020c29ee951bf2add16c44,
mlx-vlm @ 36494b42, mlx-lm @ 0d4d3d04, MLX 0.32.5) on the default GPU stream
and writes compact teacher-forced / greedy receipts for XINF-6 real cases.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
VENDOR = Path(os.environ.get("XINFER_OMLX_VENDOR", ROOT / ".work/tmp/x6/vendor_mlx_vlm"))
if not (VENDOR / "mlx_vlm").is_dir():
    raise SystemExit(f"missing pinned oMLX vendored mlx_vlm at {VENDOR}")
sys.path.insert(0, str(VENDOR))

import mlx.core as mx  # noqa: E402
import mlx.nn as nn  # noqa: E402
import mlx_vlm  # noqa: E402
import mlx_vlm.models  # noqa: E402
from mlx_vlm.models.activations import swiglu  # noqa: E402,F401

mlx_vlm.__path__.insert(0, str(VENDOR / "mlx_vlm"))
mlx_vlm.models.__path__.insert(0, str(VENDOR / "mlx_vlm" / "models"))
importlib.import_module("mlx_vlm.models.activations")
mg = importlib.import_module("mlx_vlm.models.muse_glimmer")
from mlx_vlm.models.muse_glimmer.config import ModelConfig  # noqa: E402

VISION_PREFIXES = tuple(
    prefix + component + "."
    for prefix in ("", "model.")
    for component in ("vision_tower", "vision_adapter", "vision_projection", "perception_emb_norm")
)
TOP = 16
PROBES = 64


class TextOnlyGlimmer(nn.Module):
    def __init__(self, config):
        nn.Module.__init__(self)
        self.config = config
        self.model_type = config.model_type
        self.language_model = mg.LanguageModel(config.text_config)


def sanitize_key(key: str) -> str | None:
    if "rotary_emb.inv_freq" in key:
        return None
    if key.startswith("model.language_model."):
        key = "language_model.model." + key[len("model.language_model."):]
    elif key.startswith("model."):
        key = key[len("model."):]
    elif key.startswith("lm_head."):
        key = "language_model." + key
    return key


def load(model_dir: Path):
    config = json.loads((model_dir / "config.json").read_text())
    args = ModelConfig.from_dict(config)
    started = time.time()
    weights = {}
    for shard in sorted(model_dir.glob("*.safetensors")):
        for key, value in mx.load(str(shard)).items():
            if key.startswith(VISION_PREFIXES):
                continue
            target = sanitize_key(key)
            if target is None:
                continue
            if target in weights:
                raise SystemExit(f"duplicate weight {target}")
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
    return model, time.time() - started, len(weights)


def densify_f32(model: nn.Module) -> nn.Module:
    """Replace quantized modules with dense FP32 parameters for precision-free receipts."""
    def visit(module: nn.Module) -> None:
        for name, child in list(module.items()):
            if isinstance(child, nn.QuantizedLinear):
                dense = mx.dequantize(child.weight, child.scales, child.biases,
                                      group_size=child.group_size, bits=child.bits, mode=child.mode,
                                      dtype=mx.float32)
                mx.eval(dense)
                out_dims, in_dims = dense.shape
                linear = nn.Linear(in_dims, out_dims, bias=False)
                linear.weight = dense.astype(mx.float32)
                setattr(module, name, linear)
            elif isinstance(child, nn.QuantizedEmbedding):
                dense = mx.dequantize(child.weight, child.scales, child.biases,
                                      group_size=child.group_size, bits=child.bits, mode=child.mode,
                                      dtype=mx.float32)
                mx.eval(dense)
                vocab, hidden = dense.shape
                embed = nn.Embedding(vocab, hidden)
                embed.weight = dense.astype(mx.float32)
                setattr(module, name, embed)
            elif isinstance(child, nn.Module):
                visit(child)
            elif isinstance(child, mx.array) and child.dtype != mx.float32:
                setattr(module, name, child.astype(mx.float32))
    visit(model)
    mx.eval(model.parameters())
    return model


def verify_vendor() -> None:
    manifest = json.loads((ROOT / "xinfer/fixtures/glimmer-vendor.json").read_text())
    for rel, digest in manifest["files"].items():
        path = VENDOR / rel
        if not path.is_file():
            raise SystemExit(f"missing vendored file {rel}; extract omlx @ {manifest['omlx_revision']} {manifest['omlx_path']}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != digest:
            raise SystemExit(f"vendored file hash mismatch: {rel}")


def probe_ids(vocab: int) -> list[int]:
    ids = []
    state = 0x9E3779B97F4A7C15
    while len(ids) < PROBES:
        state = (state * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
        value = (state >> 33) % vocab
        if value not in ids:
            ids.append(value)
    return sorted(ids)


def top_of(row: list[float], k: int):
    order = sorted(range(len(row)), key=lambda i: -row[i])[:k]
    return [[int(i), round(float(row[i]), 6)] for i in order]


def row_receipt(row: list[float], probes: list[int]):
    top = top_of(row, TOP)
    margin = top[0][1] - top[1][1]
    return {
        "argmax": top[0][0],
        "margin": round(margin, 6),
        "top": top,
        "probes": {str(i): round(float(row[i]), 6) for i in probes},
    }


def template_messages(body: dict) -> list:
    """Decode OpenAI string tool-call arguments to mappings, as the template requires."""
    messages = []
    for message in body["messages"]:
        out = dict(message)
        if message.get("tool_calls"):
            calls = []
            for call in message["tool_calls"]:
                fn = dict(call.get("function") or {})
                raw = fn.get("arguments")
                if isinstance(raw, str):
                    fn["arguments"] = json.loads(raw)
                calls.append({"id": call.get("id"), "type": call.get("type", "function"), "function": fn})
            out["tool_calls"] = calls
        messages.append(out)
    return messages


def main() -> int:
    if len(sys.argv) < 4 or sys.argv[1] not in ("receipts", "receipts-f32"):
        print(__doc__)
        return 2
    f32_mode = sys.argv[1] == "receipts-f32"
    cases_path = Path(sys.argv[2])
    out_path = Path(sys.argv[3])
    model_dir = Path(sys.argv[4]) if len(sys.argv) > 4 else ROOT / ".work/tmp/x6/model"
    meta = Path(sys.argv[5]) if len(sys.argv) > 5 else ROOT / ".work/tmp/x6/hf"
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(str(meta), local_files_only=True)
    verify_vendor()
    fixture = json.loads(cases_path.read_text())
    current_date = fixture["current_date"]
    vocab = 202048
    probes = probe_ids(vocab)
    model, load_seconds, tensor_count = load(model_dir)
    if f32_mode:
        densify_f32(model)
    payload = {
        "checkpoint_revision": "a1db109ecb5c61a0d95db69aa093311d5c7a0165",
        "reference": "omlx-5a4b2262-vendored-mlx_vlm-muse_glimmer",
        "vendor_manifest": "xinfer/fixtures/glimmer-vendor.json",
        "precision": "f32" if f32_mode else "bf16",
        "device": str(mx.default_device()),
        "load_seconds": round(load_seconds, 2),
        "text_tensors": tensor_count,
        "probes": probes,
        "cases": {},
    }
    for case in fixture["cases"]:
        name = case["name"]
        body = json.loads(case["body"])
        kwargs = dict(tokenize=False, add_generation_prompt=True, current_date=current_date)
        kwargs.update(body.get("chat_template_kwargs") or {})
        if body.get("tools") is not None:
            kwargs["tools"] = body["tools"]
        prompt_text = tok.apply_chat_template(template_messages(body), **kwargs)
        prompt_ids = list(tok.encode(prompt_text, add_special_tokens=False))
        suffix = case.get("forced_suffix")
        suffix_ids = list(tok.encode(suffix, add_special_tokens=False)) if suffix is not None else []
        full_ids = prompt_ids + suffix_ids
        started = time.time()
        logits = model.language_model(mx.array([full_ids], dtype=mx.int32)).logits[0].astype(mx.float32)
        mx.eval(logits)
        entry = {
            "prompt_tokens": len(prompt_ids),
            "prompt_sha256": hashlib.sha256(json.dumps(prompt_ids, separators=(",", ":")).encode()).hexdigest(),
            "full_tokens": len(full_ids),
            "positions": {},
        }
        rows = logits.tolist()
        for pos in case["positions"]:
            entry["positions"][str(pos)] = row_receipt(rows[pos], probes)
        if case.get("greedy", 0) > 0:
            cache = model.language_model.make_cache()
            last = model.language_model(mx.array([prompt_ids], dtype=mx.int32), cache=cache)
            row = last.logits[0, -1].astype(mx.float32)
            mx.eval(row)
            generated = []
            steps = []
            for _ in range(case["greedy"]):
                values = row.tolist()
                receipt = row_receipt(values, probes[:8])
                token = receipt["argmax"]
                generated.append(token)
                steps.append(receipt)
                step = model.language_model(mx.array([[token]], dtype=mx.int32), cache=cache)
                row = step.logits[0, -1].astype(mx.float32)
                mx.eval(row)
            entry["greedy_tokens"] = generated
            entry["greedy_steps"] = steps
        entry["seconds"] = round(time.time() - started, 2)
        payload["cases"][name] = entry
        print(f"case {name}: {entry['seconds']}s", flush=True)
    out_path.write_text(json.dumps(payload, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
