"""Independent scalar Glimmer-in-miniature reference and synthetic weight generator (tooling only).

Computes every donor-defined activation in f64 with explicit f32 rounding at
donor materialization points and writes deterministic synthetic affine weights
(f32 scales/biases, group 64) for the two registered tiny configs.
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
from dataclasses import dataclass
from pathlib import Path

F32 = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]  # noqa: E731


def stream(seed: bytes, n: int) -> list[int]:
    out, counter = [], 0
    while len(out) < n:
        digest = hashlib.sha256(seed + counter.to_bytes(4, "little")).digest()
        out.extend(digest)
        counter += 1
    return out[:n]


@dataclass
class Config:
    name: str
    hidden: int
    inter: int
    heads: int
    kv_heads: int
    head_dim: int
    vocab: int
    layers: list[str]
    thetas: list[int]
    window: int
    rms_eps: float
    post_eps: float
    qk_scale: float
    output_multiplier: float
    softcap: float


CONFIGS = {
    "mini-a": Config("mini-a", 64, 128, 4, 2, 16, 48,
                     ["sliding", "sliding", "full", "sliding"],
                     [500000, 500000, 0, 500000],
                     3, 1e-5, 1e-8, 3.87, 0.19611613513818404, 20.0),
    "mini-b": Config("mini-b", 64, 64, 2, 1, 32, 24,
                     ["sliding", "full", "sliding"],
                     [500000, 0, 500000],
                     2, 1e-5, 1e-8, 3.87, 0.19611613513818404, 20.0),
}

BITS = {
    "mini-a": {"embed": 5, "lm_head": 6, "default": 4, "overrides": {(2, "mlp.down_proj"): 5, (2, "self_attn.o_proj"): 5, (3, "mlp.down_proj"): 6, (3, "self_attn.o_proj"): 6}},
    "mini-b": {"embed": 5, "lm_head": 6, "default": 4, "overrides": {(1, "self_attn.o_proj"): 6}},
}


def groups(width: int) -> int:
    return width // 64


def make_affine(seed: bytes, rows: int, cols: int, bits: int, tag: str) -> tuple[list[int], list[float], list[float]]:
    g = groups(cols)
    count = rows * g
    raw = stream(seed + tag.encode(), count * 64 + count * 8)
    mask = (1 << bits) - 1
    codes = [raw[i] & mask for i in range(count * 64)]
    scale_src = raw[count * 64:]
    scales, biases = [], []
    for i in range(count):
        s = 0.0078125 * (1 + (scale_src[i * 2] % 5)) / 2
        b = ((scale_src[i * 2 + 1] % 17) - 8) / 32.0
        scales.append(F32(s))
        biases.append(F32(b))
    return codes, scales, biases


def pack_codes(codes: list[int], bits: int) -> list[int]:
    words, acc, have = [], 0, 0
    for code in codes:
        acc |= code << have
        have += bits
        if have >= 32:
            words.append(acc & 0xFFFFFFFF)
            acc >>= 32
            have -= 32
    if have > 0:
        words.append(acc & 0xFFFFFFFF)
    return words


def unpack_codes(packed: list[int], bits: int, count: int) -> list[int]:
    out, have, acc, wi = [], 0, 0, 0
    for _ in range(count):
        while have < bits:
            acc |= packed[wi] << have
            wi += 1
            have += 32
        out.append(acc & ((1 << bits) - 1))
        acc >>= bits
        have -= bits
    return out


def verify_packing() -> None:
    for bits in (4, 5, 6):
        codes, scales, biases = make_affine(b"LAB-2-XINF-2-packing", 2, 128, bits, f"check{bits}")
        packed = pack_codes(codes, bits)
        if len(packed) != (len(codes) * bits + 31) // 32:
            raise AssertionError(f"packed length for {bits} bits")
        decoded = []
        for i in range(len(codes)):
            value = 0
            for b in range(bits):
                index = i * bits + b
                value |= ((packed[index // 32] >> (index % 32)) & 1) << b
            decoded.append(value)
        if decoded != codes:
            raise AssertionError(f"bit extraction mismatch for {bits} bits")
        if unpack_codes(packed, bits, len(codes)) != codes:
            raise AssertionError(f"unpack mismatch for {bits} bits")
        if len(set(codes)) < (1 << bits) // 2 or min(codes) != 0 or max(codes) != (1 << bits) - 1:
            raise AssertionError(f"unsigned range not exercised for {bits} bits")
        rows = dequant_matrix(2, 128, codes, scales, biases, bits)
        for c in range(128):
            gidx = c // 64
            expected = F32(codes[gidx * 64 + (c % 64)] * scales[gidx] + biases[gidx])
            if rows[0][c] != expected:
                raise AssertionError(f"dequant mismatch for {bits} bits at {c}")


def dequant_matrix(rows: int, cols: int, codes: list[int], scales: list[float], biases: list[float], bits: int) -> list[list[float]]:
    g = groups(cols)
    out = []
    for r in range(rows):
        row = []
        for c in range(cols):
            i = r * g + (c // 64)
            q = codes[i * 64 + (c % 64)]
            row.append(F32(q * scales[i] + biases[i]))
        out.append(row)
    return out


DEFAULT_BITS = {"embed": 5, "lm_head": 6, "default": 4, "overrides": {}}


def weight_bits(cfg: Config, layer: int | None, name: str) -> int:
    spec = BITS.get(cfg.name, DEFAULT_BITS)
    if layer is None:
        return spec["embed"] if name == "embed_tokens" else spec["lm_head"]
    for (l, suffix), bits in spec["overrides"].items():
        if l == layer and suffix == name:
            return bits
    return spec["default"]


def weight_shapes(cfg: Config) -> list[tuple[str, int, int, int | None]]:
    shapes = [("embed_tokens", cfg.vocab, cfg.hidden, None), ("lm_head", cfg.vocab, cfg.hidden, None)]
    for layer in range(len(cfg.layers)):
        shapes += [
            (f"layers.{layer}.self_attn.q_proj", cfg.heads * cfg.head_dim, cfg.hidden, layer),
            (f"layers.{layer}.self_attn.k_proj", cfg.kv_heads * cfg.head_dim, cfg.hidden, layer),
            (f"layers.{layer}.self_attn.v_proj", cfg.kv_heads * cfg.head_dim, cfg.hidden, layer),
            (f"layers.{layer}.self_attn.o_proj", cfg.hidden, cfg.heads * cfg.head_dim, layer),
            (f"layers.{layer}.self_attn.gate_proj", cfg.heads * cfg.head_dim, cfg.hidden, layer),
            (f"layers.{layer}.mlp.gate_proj", cfg.inter, cfg.hidden, layer),
            (f"layers.{layer}.mlp.up_proj", cfg.inter, cfg.hidden, layer),
            (f"layers.{layer}.mlp.down_proj", cfg.hidden, cfg.inter, layer),
        ]
    return shapes


def build_weights(cfg: Config, seed: bytes) -> dict[str, tuple[list[int], list[float], list[float]]]:
    weights = {}
    for name, rows, cols, layer in weight_shapes(cfg):
        bits = weight_bits(cfg, layer, name.split(".", 2)[-1] if layer is not None else name)
        codes, scales, biases = make_affine(seed, rows, cols, bits, f"{cfg.name}:{name}")
        weights[name] = (pack_codes(codes, bits), scales, biases, bits)
    # norm weights: centered norms start at 0 weight, seed small values; final norm ordinary
    raw = stream(seed + b"norms", 64 * 8)
    def norm_vals(tag: str, n: int) -> list[float]:
        seed2 = seed + tag.encode()
        values = []
        for i in range(n):
            b = (stream(seed2 + i.to_bytes(2, "little"), 1)[0] % 17) - 8
            values.append(F32(b / 32.0))
        return values
    for layer in range(len(cfg.layers)):
        for suffix in ("input_layernorm", "post_attention_layernorm", "pre_feedforward_layernorm", "post_feedforward_layernorm"):
            weights[f"layers.{layer}.{suffix}.weight"] = norm_vals(f"{cfg.name}:{layer}:{suffix}", cfg.hidden)
    weights["norm.weight"] = norm_vals(f"{cfg.name}:final", cfg.hidden)
    return weights


def bf16_round(value: float) -> float:
    bits = struct.unpack("<I", struct.pack("<f", value))[0]
    rounded = bits + 0x7FFF + ((bits >> 16) & 1)
    return struct.unpack("<f", struct.pack("<I", rounded & 0xFFFF0000))[0]


def bf16_bytes(value: float) -> bytes:
    bits = struct.unpack("<I", struct.pack("<f", bf16_round(value)))[0]
    return struct.pack("<H", bits >> 16)


def build_weights_bf16(cfg: Config, seed: bytes) -> dict:
    weights = build_weights(cfg, seed)
    out = {}
    for name, value in weights.items():
        if name.endswith(".weight") and isinstance(value, list) and value and isinstance(value[0], float):
            out[name] = [bf16_round(v) for v in value]
        else:
            packed, scales, biases, bits = value
            out[name] = (packed, [bf16_round(v) for v in scales], [bf16_round(v) for v in biases], bits)
    return out


def tensor_dict_bf16(cfg: Config, seed: bytes) -> dict[str, tuple[str, list[int], bytes]]:
    weights = build_weights_bf16(cfg, seed)
    tensors = {}
    shapes = {name: (rows, cols) for name, rows, cols, _ in weight_shapes(cfg)}
    for name, value in weights.items():
        if name.endswith(".weight") and isinstance(value, list) and value and isinstance(value[0], float):
            payload = b"".join(bf16_bytes(v) for v in value)
            tensors[raw_key(f"language_model.model.{name[:-7]}", "weight")] = ("BF16", [len(value)], payload)
            continue
        packed, scales, biases, bits = value
        rows, cols = shapes[name]
        groups = cols // 64
        canonical = "language_model.lm_head" if name == "lm_head" else f"language_model.model.{name}"
        tensors[raw_key(canonical, "weight")] = ("U32", [rows, cols * bits // 32], struct.pack(f"<{len(packed)}I", *packed))
        tensors[raw_key(canonical, "scales")] = ("BF16", [rows, groups], b"".join(bf16_bytes(v) for v in scales))
        tensors[raw_key(canonical, "biases")] = ("BF16", [rows, groups], b"".join(bf16_bytes(v) for v in biases))
    tensors["model.language_model.layers.0.self_attn.rotary_emb.inv_freq"] = (
        "F32", [cfg.head_dim // 2], struct.pack(f"<{cfg.head_dim // 2}f", *[1.0] * (cfg.head_dim // 2)))
    return tensors


def write_safetensors(path: Path, tensors: dict[str, tuple[str, list[int], bytes]]) -> None:
    header, payload, offset = {}, bytearray(), 0
    for name, (dtype, shape, data) in tensors.items():
        header[name] = {"dtype": dtype, "shape": shape, "data_offsets": [offset, offset + len(data)]}
        payload.extend(data)
        offset += len(data)
    raw = json.dumps(header, separators=(",", ":")).encode()
    while len(raw) % 8:
        raw += b" "
    path.write_bytes(struct.pack("<Q", len(raw)) + raw + bytes(payload))


def raw_key(canonical: str, suffix: str) -> str:
    if canonical == "language_model.lm_head":
        return f"lm_head.{suffix}"
    if canonical.startswith("language_model.model."):
        return "model.language_model." + canonical[len("language_model.model."):] + f".{suffix}"
    raise ValueError(canonical)


def quant_modules(cfg: Config) -> list[str]:
    names = ["language_model.model.embed_tokens", "language_model.lm_head"]
    for layer in range(len(cfg.layers)):
        for sub in ("self_attn.q_proj", "self_attn.k_proj", "self_attn.v_proj", "self_attn.o_proj",
                    "self_attn.gate_proj", "mlp.gate_proj", "mlp.up_proj", "mlp.down_proj"):
            names.append(f"language_model.model.layers.{layer}.{sub}")
    return names


def module_bits(cfg: Config, module: str) -> int:
    if module.endswith("embed_tokens"):
        return weight_bits(cfg, None, "embed_tokens")
    if module.endswith("lm_head"):
        return weight_bits(cfg, None, "lm_head")
    rest = module.split("language_model.model.layers.", 1)[1]
    layer_text, sub = rest.split(".", 1)
    return weight_bits(cfg, int(layer_text), sub)


def quant_fixture(cfg: Config) -> dict:
    spec = BITS.get(cfg.name, DEFAULT_BITS)
    default = spec["default"]
    out: dict = {"group_size": 64, "bits": default, "mode": "affine"}
    for module in quant_modules(cfg):
        bits = module_bits(cfg, module)
        if bits != default:
            out[module] = {"bits": bits, "group_size": 64, "mode": "affine"}
    return out


def metadata_fixture(cfg: Config) -> dict:
    return {"text_config": {
        "hidden_size": cfg.hidden, "intermediate_size": cfg.inter,
        "num_attention_heads": cfg.heads, "num_key_value_heads": cfg.kv_heads,
        "head_dim": cfg.head_dim, "vocab_size": cfg.vocab,
        "num_hidden_layers": len(cfg.layers), "sliding_window": cfg.window,
        "max_position_embeddings": 4096, "rms_norm_eps": cfg.rms_eps,
        "post_norm_eps": cfg.post_eps, "qk_scale_factor": cfg.qk_scale,
        "output_multiplier": cfg.output_multiplier, "final_logit_softcapping": cfg.softcap,
        "layer_types": ["full_attention" if t == "full" else "sliding_attention" for t in cfg.layers],
        "layer_rope_theta": [t if t else 0 for t in cfg.thetas],
    }}


def tensor_dict(cfg: Config, seed: bytes) -> dict[str, tuple[str, list[int], bytes]]:
    weights = build_weights(cfg, seed)
    tensors = {}
    shapes = {name: (rows, cols) for name, rows, cols, _ in weight_shapes(cfg)}
    for name, value in weights.items():
        if name.endswith(".weight") and isinstance(value, list) and value and isinstance(value[0], float):
            tensors[raw_key(f"language_model.model.{name[:-7]}", "weight")] = (
                "F32", [len(value)], struct.pack(f"<{len(value)}f", *value))
            continue
        packed, scales, biases, bits = value
        rows, cols = shapes[name]
        groups = cols // 64
        canonical = "language_model.lm_head" if name == "lm_head" else f"language_model.model.{name}"
        tensors[raw_key(canonical, "weight")] = ("U32", [rows, cols * bits // 32], struct.pack(f"<{len(packed)}I", *packed))
        tensors[raw_key(canonical, "scales")] = ("F32", [rows, groups], struct.pack(f"<{len(scales)}f", *scales))
        tensors[raw_key(canonical, "biases")] = ("F32", [rows, groups], struct.pack(f"<{len(biases)}f", *biases))
    tensors["model.language_model.layers.0.self_attn.rotary_emb.inv_freq"] = (
        "F32", [cfg.head_dim // 2], struct.pack(f"<{cfg.head_dim // 2}f", *[1.0] * (cfg.head_dim // 2)))
    return tensors


def export(cfg: Config, seed: bytes, directory: Path) -> None:
    verify_packing()
    directory.mkdir(parents=True, exist_ok=True)
    tensors = tensor_dict(cfg, seed)
    write_safetensors(directory / f"{cfg.name}.safetensors", tensors)
    write_safetensors(directory / f"{cfg.name}-bf16.safetensors", tensor_dict_bf16(cfg, seed))
    vision = dict(tensors)
    vision["vision_tower.layers.0.weight"] = ("F32", [2], struct.pack("<2f", 1.0, 2.0))
    vision["vision_projection.weight"] = ("F32", [1], struct.pack("<1f", 0.5))
    write_safetensors(directory / f"{cfg.name}-vision.safetensors", vision)
    (directory / f"{cfg.name}.json").write_text(json.dumps(metadata_fixture(cfg), indent=1) + "\n")
    (directory / f"{cfg.name}.quant.json").write_text(json.dumps(quant_fixture(cfg), indent=1) + "\n")
    # negative containers: same valid sf container, wrong model content
    missing = dict(tensors)
    del missing["model.language_model.embed_tokens.biases"]
    write_safetensors(directory / f"{cfg.name}-missing.safetensors", missing)
    extra = dict(tensors)
    extra["language_model.extra.weight"] = ("F32", [1], struct.pack("<1f", 0.0))
    write_safetensors(directory / f"{cfg.name}-extra.safetensors", extra)
    wrong_shape = dict(tensors)
    dtype, shape, data = wrong_shape["model.language_model.layers.0.input_layernorm.weight"]
    wrong_shape["model.language_model.layers.0.input_layernorm.weight"] = (dtype, [shape[0], 1], data)
    write_safetensors(directory / f"{cfg.name}-shape.safetensors", wrong_shape)
    wrong_dtype = dict(tensors)
    dtype, shape, data = wrong_dtype["model.language_model.norm.weight"]
    wrong_dtype["model.language_model.norm.weight"] = ("I32", shape, data)
    write_safetensors(directory / f"{cfg.name}-dtype.safetensors", wrong_dtype)
    wrong_quant = dict(tensors)
    dtype, shape, data = wrong_quant["model.language_model.embed_tokens.weight"]
    wrong_quant["model.language_model.embed_tokens.weight"] = (dtype, [shape[0] * 2, shape[1] // 2], data)
    write_safetensors(directory / f"{cfg.name}-qshape.safetensors", wrong_quant)


def rms_norm(x: list[float], eps: float) -> list[float]:
    variance = sum(v * v for v in x) / len(x)
    scale = 1.0 / math.sqrt(variance + eps)
    return [F32(v * scale) for v in x]


def centered_norm(x: list[float], weight: list[float], eps: float) -> list[float]:
    variance = sum(v * v for v in x) / len(x)
    inv = 1.0 / math.sqrt(variance + eps)
    return [F32(F32(v * inv) * (1.0 + w)) for v, w in zip(x, weight)]


def matmul_vec_affine(x: list[float], rows: int, cols: int, codes, scales, biases, bits: int) -> list[float]:
    g = groups(cols)
    out = []
    for r in range(rows):
        total = 0.0
        for c in range(cols):
            i = r * g + (c // 64)
            w = F32(codes[i * 64 + (c % 64)] * scales[i] + biases[i])
            total += x[c] * w
        out.append(F32(total))
    return out


def silu(x: float) -> float:
    return x / (1.0 + math.exp(-x))


def forward(cfg: Config, weights: dict, tokens: list[int]) -> dict[str, list[float]]:
    def lin(x_seq: list[list[float]], name: str, rows: int, cols: int) -> list[list[float]]:
        packed, scales, biases, bits = weights[name]
        g = groups(cols)
        codes = unpack_codes(packed, bits, rows * cols)
        return [matmul_vec_affine(x, rows, cols, codes, scales, biases, bits) for x in x_seq]

    tracers: dict[str, list[float]] = {}
    embed_packed, embed_scales, embed_biases, embed_bits = weights["embed_tokens"]
    embed_codes = unpack_codes(embed_packed, embed_bits, cfg.vocab * cfg.hidden)
    g = groups(cfg.hidden)
    hidden = []
    for token in tokens:
        row = []
        for c in range(cfg.hidden):
            i = token * g + (c // 64)
            row.append(F32(embed_codes[i * 64 + (c % 64)] * embed_scales[i] + embed_biases[i]))
        hidden.append(rms_norm(row, cfg.rms_eps))
    tracers["embedding"] = [v for row in hidden for v in row]
    seq = len(tokens)
    for li, kind in enumerate(cfg.layers):
        residual = [row[:] for row in hidden]
        normed = [centered_norm(row, weights[f"layers.{li}.input_layernorm.weight"], cfg.rms_eps) for row in hidden]
        q_full = lin(normed, f"layers.{li}.self_attn.q_proj", cfg.heads * cfg.head_dim, cfg.hidden)
        k_full = lin(normed, f"layers.{li}.self_attn.k_proj", cfg.kv_heads * cfg.head_dim, cfg.hidden)
        v_full = lin(normed, f"layers.{li}.self_attn.v_proj", cfg.kv_heads * cfg.head_dim, cfg.hidden)
        gate_full = lin(normed, f"layers.{li}.self_attn.gate_proj", cfg.heads * cfg.head_dim, cfg.hidden)
        q_heads, k_heads, v_heads, gate_heads = [], [], [], []
        for h in range(cfg.heads):
            q = [rms_norm(q_full[t][h * cfg.head_dim:(h + 1) * cfg.head_dim], cfg.rms_eps) for t in range(seq)]
            q = [[F32(v * cfg.qk_scale) for v in row] for row in q]
            q = rope(cfg, li, q)
            q_heads.append(q)
            gate_heads.append([gate_full[t][h * cfg.head_dim:(h + 1) * cfg.head_dim] for t in range(seq)])
        for h in range(cfg.kv_heads):
            k = [rms_norm(k_full[t][h * cfg.head_dim:(h + 1) * cfg.head_dim], cfg.rms_eps) for t in range(seq)]
            k = rope(cfg, li, k)
            k_heads.append(k)
            v_heads.append([v_full[t][h * cfg.head_dim:(h + 1) * cfg.head_dim] for t in range(seq)])
        tracers[f"layer{li}.normed"] = [v for row in normed for v in row]
        tracers[f"layer{li}.q"] = [v for head in q_heads for row in head for v in row]
        tracers[f"layer{li}.k"] = [v for head in k_heads for row in head for v in row]
        tracers[f"layer{li}.v"] = [v for head in v_heads for row in head for v in row]
        tracers[f"layer{li}.gate"] = [v for row in gate_full for v in row]
        attn_out = []
        for t in range(seq):
            concat = []
            for h in range(cfg.heads):
                kv = h * cfg.kv_heads // cfg.heads
                qv = q_heads[h][t]
                keys = k_heads[kv]
                values = v_heads[kv]
                start, end = visible(t, cfg.window if kind == "sliding" else 0)
                scores = []
                for pos in range(start, end):
                    scores.append(F32(sum(q * k for q, k in zip(qv, keys[pos])) / math.sqrt(cfg.head_dim)))
                m = max(scores)
                exps = [math.exp(s - m) for s in scores]
                total = sum(exps)
                weights_attn = [e / total for e in exps]
                head = []
                for d in range(cfg.head_dim):
                    head.append(F32(sum(w * values[pos][d] for w, pos in zip(weights_attn, range(start, end)))))
                concat.extend(head)
            gated = [F32(c * (1.0 / (1.0 + math.exp(-g)))) for c, g in zip(concat, gate_full[t])]
            attn_out.append(gated)
        attn_proj = lin(attn_out, f"layers.{li}.self_attn.o_proj", cfg.hidden, cfg.heads * cfg.head_dim)
        tracers[f"layer{li}.attn"] = [v for row in attn_proj for v in row]
        new_hidden = []
        for t in range(seq):
            a = centered_norm(attn_proj[t], weights[f"layers.{li}.post_attention_layernorm.weight"], cfg.post_eps)
            hstate = [F32(r + v) for r, v in zip(residual[t], a)]
            mlp_in = centered_norm(hstate, weights[f"layers.{li}.pre_feedforward_layernorm.weight"], cfg.rms_eps)
            new_hidden.append((hstate, mlp_in))
        hidden = [h for h, _ in new_hidden]
        tracers[f"layer{li}.post_attn"] = [v for row in hidden for v in row]
        mlp_in_seq = [m for _, m in new_hidden]
        up = lin(mlp_in_seq, f"layers.{li}.mlp.up_proj", cfg.inter, cfg.hidden)
        gate = lin(mlp_in_seq, f"layers.{li}.mlp.gate_proj", cfg.inter, cfg.hidden)
        swiglu = [[F32(silu(gv) * uv) for gv, uv in zip(grow, urow)] for grow, urow in zip(gate, up)]
        tracers[f"layer{li}.swiglu"] = [v for row in swiglu for v in row]
        down = lin(swiglu, f"layers.{li}.mlp.down_proj", cfg.hidden, cfg.inter)
        tracers[f"layer{li}.mlp"] = [v for row in down for v in row]
        final = []
        for t in range(seq):
            f = centered_norm(down[t], weights[f"layers.{li}.post_feedforward_layernorm.weight"], cfg.post_eps)
            final.append([F32(a + b) for a, b in zip(hidden[t], f)])
        hidden = final
        tracers[f"layer{li}.out"] = [v for row in hidden for v in row]
    normed_final = [rms_norm(row, cfg.rms_eps) for row in hidden]
    normed_final = [[F32(v * w) for v, w in zip(row, weights["norm.weight"])] for row in normed_final]
    tracers["final_norm"] = [v for row in normed_final for v in row]
    logits_pre = lin(normed_final, "lm_head", cfg.vocab, cfg.hidden)
    logits = []
    for row in logits_pre:
        logits.append([F32(math.tanh(F32((v * cfg.output_multiplier) / cfg.softcap)) * cfg.softcap) for v in row])
    tracers["logits"] = [v for row in logits for v in row]
    return tracers


def visible(position: int, window: int) -> tuple[int, int]:
    end = position + 1
    if window == 0 or window >= end:
        return 0, end
    return end - window, end


def rope(cfg: Config, layer: int, seq: list[list[float]]) -> list[list[float]]:
    theta = cfg.thetas[layer]
    if theta == 0:
        return seq
    half = cfg.head_dim // 2
    out = []
    for t, row in enumerate(seq):
        cos, sin = [], []
        for i in range(half):
            freq = theta ** (-2.0 * i / cfg.head_dim)
            angle = t * freq
            cos.append(math.cos(angle))
            sin.append(math.sin(angle))
        x1, x2 = row[:half], row[half:]
        rotated = []
        for a, b, c, s in zip(x1, x2, cos, sin):
            rotated.append(F32(a * c - b * s))
        for a, b, c, s in zip(x1, x2, cos, sin):
            rotated.append(F32(b * c + a * s))
        out.append(rotated)
    return out


if __name__ == "__main__":
    import sys
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    seed = b"LAB-2-XINF-2"
    for name, cfg in CONFIGS.items():
        export(cfg, seed, root / "weights")
        (root / f"{name}.seed.json").write_text(json.dumps({"name": name, "seed": seed.decode()}, indent=1) + "\n")
    seq = [3, 1, 4, 1, 5]
    for name, cfg in CONFIGS.items():
        weights = build_weights(cfg, seed)
        result = forward(cfg, weights, seq[:5])
        (root / f"{name}-prefill.json").write_text(json.dumps(result) + "\n")
    print("wrote", root)
