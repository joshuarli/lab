"""Offline XINF-2 oracle: writes synthetic Glimmer fixtures and compares stage2 transcripts.

Tooling only: never executed inside candidate execution.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "xinfer/reference"))
import glimmer as ref  # noqa: E402

SEED = b"LAB-2-XINF-2"
SEQUENCES = {"cross": [3, 1, 4, 1, 5], "single": [0]}

BAD_CONFIGS = {
    "bad-config-json.json": "{",
    "bad-config-schema.json": json.dumps({"text_config": {"hidden_size": 64}}),
    "bad-config-layer-count.json": None,
    "bad-config-layer-type.json": None,
    "bad-config-full-layer.json": None,
    "bad-config-theta.json": None,
    "bad-config-group.json": None,
    "bad-config-heads.json": None,
    "bad-config-eps.json": None,
    "bad-config-attn-width.json": None,
}

CONFIG_ERROR_CODES = {
    "bad-config-json.json": "config-json",
    "bad-config-schema.json": "config-schema",
    "bad-config-layer-count.json": "config-layer-count",
    "bad-config-layer-type.json": "config-layer-type",
    "bad-config-full-layer.json": "config-full-layer",
    "bad-config-theta.json": "config-theta",
    "bad-config-group.json": "config-group",
    "bad-config-heads.json": "config-heads",
    "bad-config-eps.json": "config-eps",
    "bad-config-attn-width.json": "config-attention-width",
}

BAD_QUANTS = {
    "bad-quant-json.json": "{",
    "bad-quant-schema.json": json.dumps({"bits": "4", "group_size": 64, "mode": "affine"}),
    "bad-quant-layout.json": json.dumps({"bits": 4, "group_size": 32, "mode": "affine"}),
    "bad-quant-mode.json": json.dumps({"bits": 4, "group_size": 64, "mode": "mxfp4"}),
    "bad-quant-bits.json": json.dumps({"bits": 3, "group_size": 64, "mode": "affine"}),
    "bad-quant-empty.json": json.dumps({"group_size": 64, "mode": "affine"}),
    "bad-quant-override.json": json.dumps({"bits": 4, "group_size": 64, "mode": "affine",
                                           "language_model.lm_head": {"bits": 3, "group_size": 64, "mode": "affine"}}),
    "bad-quant-override-layout.json": json.dumps({"bits": 4, "group_size": 64, "mode": "affine",
                                                  "language_model.lm_head": {"bits": 6, "group_size": 32, "mode": "affine"}}),
    "bad-quant-override-schema.json": json.dumps({"bits": 4, "group_size": 64, "mode": "affine",
                                                  "language_model.lm_head": 6}),
}

QUANT_ERROR_CODES = {
    "bad-quant-json.json": "quant-json",
    "bad-quant-schema.json": "quant-schema",
    "bad-quant-layout.json": "quant-layout",
    "bad-quant-mode.json": "quant-layout",
    "bad-quant-bits.json": "quant-bits",
    "bad-quant-empty.json": "quant-schema",
    "bad-quant-override.json": "quant-bits",
    "bad-quant-override-layout.json": "quant-layout",
    "bad-quant-override-schema.json": "quant-schema",
}

def config_variants() -> None:
    base = ref.metadata_fixture(ref.CONFIGS["mini-a"])
    variants = {}
    def mutate(**changes):
        data = json.loads(json.dumps(base))
        data["text_config"].update(changes)
        return json.dumps(data)
    variants["bad-config-layer-count.json"] = mutate(num_hidden_layers=5)
    variants["bad-config-layer-type.json"] = mutate(layer_types=["linear_attention", "sliding_attention", "full_attention", "sliding_attention"])
    variants["bad-config-full-layer.json"] = mutate(layer_types=["sliding_attention", "sliding_attention", "sliding_attention", "sliding_attention"])
    variants["bad-config-theta.json"] = mutate(layer_rope_theta=[500000.0, 500000.0, -1, 500000.0])
    variants["bad-config-group.json"] = mutate(hidden_size=32)
    variants["bad-config-heads.json"] = mutate(num_key_value_heads=3)
    variants["bad-config-eps.json"] = mutate(rms_norm_eps=0.0)
    variants["bad-config-attn-width.json"] = mutate(num_attention_heads=2, head_dim=16)
    return variants


def check_real_metadata() -> None:
    real = json.loads((ROOT / "xinfer/glimmer.json").read_text())
    cfg = real["text_config"]
    quant = real["quantization"]
    tensors = json.loads((ROOT / "xinfer/fixtures/glimmer-tensors.json").read_text())
    assert tensors["revision"] == "a1db109ecb5c61a0d95db69aa093311d5c7a0165"
    table = tensors["tensors"]
    layers = cfg["num_hidden_layers"]
    quant_modules = ["language_model.model.embed_tokens", "language_model.lm_head"]
    for i in range(layers):
        for sub in ("self_attn.q_proj", "self_attn.k_proj", "self_attn.v_proj", "self_attn.o_proj",
                    "self_attn.gate_proj", "mlp.gate_proj", "mlp.up_proj", "mlp.down_proj"):
            quant_modules.append(f"language_model.model.layers.{i}.{sub}")
    norm_modules = ["language_model.model.norm"]
    for i in range(layers):
        for sub in ("input_layernorm", "post_attention_layernorm", "pre_feedforward_layernorm", "post_feedforward_layernorm"):
            norm_modules.append(f"language_model.model.layers.{i}.{sub}")
    expected = set()
    overrides = {k: v for k, v in quant.items() if isinstance(v, dict)}
    assert set(overrides) <= set(quant_modules)
    bits_for = {k: v["bits"] for k, v in overrides.items()}
    shapes = {}
    for i in range(layers):
        prefix = f"language_model.model.layers.{i}"
        shapes[prefix + ".self_attn.q_proj"] = (cfg["num_attention_heads"] * cfg["head_dim"], cfg["hidden_size"])
        shapes[prefix + ".self_attn.k_proj"] = (cfg["num_key_value_heads"] * cfg["head_dim"], cfg["hidden_size"])
        shapes[prefix + ".self_attn.v_proj"] = (cfg["num_key_value_heads"] * cfg["head_dim"], cfg["hidden_size"])
        shapes[prefix + ".self_attn.o_proj"] = (cfg["hidden_size"], cfg["num_attention_heads"] * cfg["head_dim"])
        shapes[prefix + ".self_attn.gate_proj"] = (cfg["num_attention_heads"] * cfg["head_dim"], cfg["hidden_size"])
        shapes[prefix + ".mlp.gate_proj"] = (cfg["intermediate_size"], cfg["hidden_size"])
        shapes[prefix + ".mlp.up_proj"] = (cfg["intermediate_size"], cfg["hidden_size"])
        shapes[prefix + ".mlp.down_proj"] = (cfg["hidden_size"], cfg["intermediate_size"])
    shapes["language_model.model.embed_tokens"] = (cfg["vocab_size"], cfg["hidden_size"])
    shapes["language_model.lm_head"] = (cfg["vocab_size"], cfg["hidden_size"])
    for module in quant_modules:
        rows, cols = shapes[module]
        bits = bits_for.get(module, quant["bits"])
        expected.update([module + ".weight", module + ".scales", module + ".biases"])
        assert table[module + ".weight"] == ["U32", [rows, cols * bits // 32]], module
        assert table[module + ".scales"] == ["BF16", [rows, cols // 64]], module
        assert table[module + ".biases"] == ["BF16", [rows, cols // 64]], module
    for module in norm_modules:
        expected.add(module + ".weight")
        assert table[module + ".weight"] == ["BF16", [cfg["hidden_size"]]], module
    vision = [n for n in table if n not in expected]
    assert len(vision) == 809
    for name in vision:
        assert name.startswith(("vision_tower.", "vision_adapter.", "vision_projection.")), name
    pin = json.loads((ROOT / "xinfer/fixtures/glimmer-pin.json").read_text())
    assert pin["revision"] == tensors["revision"]
    paths = {e["path"]: e for e in pin["files"]}
    assert paths["config.json"]["size"] == 31499 and paths["tokenizer.json"]["size"] == 28129897
    assert paths["chat_template.jinja"]["size"] == 17034 and len(paths["chat_template.jinja"]["sha256"]) == 64
    shards = sorted(p for p in paths if p.endswith(".safetensors"))
    assert shards == [f"model-0000{i}-of-00005.safetensors" for i in range(1, 6)]
    assert sum(paths[p]["size"] for p in shards) == 20558746941


def prepare(directory: Path) -> None:
    check_real_metadata()
    directory.mkdir(parents=True, exist_ok=True)
    for cfg in ref.CONFIGS.values():
        ref.export(cfg, SEED, directory)
    for name, text in config_variants().items():
        (directory / name).write_text(text + "\n")
    base = ref.metadata_fixture(ref.CONFIGS["mini-a"])
    reduced = json.loads(json.dumps(base))
    del reduced["text_config"]["layer_types"]
    del reduced["text_config"]["layer_rope_theta"]
    (directory / "mini-a-defaults.json").write_text(json.dumps(reduced) + "\n")
    roped = json.loads(json.dumps(reduced))
    roped["text_config"]["rope_parameters"] = {"rope_theta": 250000.0}
    (directory / "mini-a-rope-param.json").write_text(json.dumps(roped) + "\n")
    for name, text in BAD_CONFIGS.items():
        if not (directory / name).exists():
            (directory / name).write_text(text + "\n")
    for name, text in BAD_QUANTS.items():
        (directory / name).write_text(text + "\n")
    (directory / "glimmer.json").write_text((ROOT / "xinfer/glimmer.json").read_text())
    unknown = ref.quant_fixture(ref.CONFIGS["mini-a"])
    unknown["language_model.extra"] = {"bits": 6, "group_size": 64, "mode": "affine"}
    (directory / "mini-a-unknown-quant.json").write_text(json.dumps(unknown) + "\n")
    for fixture in ("glimmer-pin.json", "glimmer-tensors.json"):
        (directory / fixture).write_text((ROOT / "xinfer/fixtures" / fixture).read_text())


def reference(cfg: ref.Config, bf16: bool = False) -> dict:
    weights = ref.build_weights_bf16(cfg, SEED) if bf16 else ref.build_weights(cfg, SEED)
    out = {}
    for tag, tokens in SEQUENCES.items():
        out[tag] = ref.forward(cfg, weights, tokens)
    return out


def close(actual, expected, rel: float, absolute: float, path: str) -> str | None:
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            return f"{path}: length {len(actual) if isinstance(actual, list) else actual!r} != {len(expected)}"
        for i, (a, e) in enumerate(zip(actual, expected)):
            problem = close(a, e, rel, absolute, f"{path}[{i}]")
            if problem:
                return problem
        return None
    if isinstance(expected, float):
        if not isinstance(actual, (int, float)) or isinstance(actual, bool):
            return f"{path}: {actual!r} is not a number"
        tolerance = max(absolute, rel * abs(expected))
        if not math.isfinite(actual) or abs(actual - expected) > tolerance:
            return f"{path}: {actual!r} != {expected!r} (tolerance {tolerance})"
        return None
    if type(actual) is not type(expected) or actual != expected:
        return f"{path}: {actual!r} != {expected!r}"
    return None


def check(actual_path: Path, dev: str) -> int:
    lines = actual_path.read_text().splitlines()
    records: dict[str, object] = {}
    for line in lines:
        if not line.strip():
            continue
        name, sep, raw = line.partition(" ")
        if not sep:
            print(f"malformed row: {line[:120]}")
            return 1
        if name in records:
            print(f"duplicate case {name}")
            return 1
        records[name] = json.loads(raw)

    problems: list[tuple[str, str]] = []
    def expect(key: str, expected, rel=0.0, absolute=0.0, tag="exact") -> None:
        if key not in records:
            problems.append((tag, f"missing {key}"))
            return
        if isinstance(expected, (int, float)) and not isinstance(expected, bool) and isinstance(expected, float):
            problem = close(records[key], expected, rel, absolute, key)
        else:
            problem = close(records[key], expected, rel, absolute, key)
        if problem:
            problems.append((tag, problem))

    # config
    for cfg in ref.CONFIGS.values():
        meta = ref.metadata_fixture(cfg)["text_config"]
        for key, value in meta.items():
            expected = float(value) if key in ("rms_norm_eps", "post_norm_eps", "qk_scale_factor", "output_multiplier", "final_logit_softcapping") else value
            if key == "layer_rope_theta":
                expected = [float(v) for v in value]
            if isinstance(expected, float):
                expect(f"config.{cfg.name}.{key}", expected, 0.0, 0.0, tag="config")
            else:
                expect(f"config.{cfg.name}.{key}", expected, tag="config")
        expect(f"config.{cfg.name}.max_position_embeddings", meta["max_position_embeddings"], tag="config")
    for name, code in CONFIG_ERROR_CODES.items():
        expect(f"error.config.{name}", code, tag="config")
    layers = len(ref.CONFIGS["mini-a"].layers)
    derived_types = ["full_attention" if (layers - 1 - index) % 4 == 0 else "sliding_attention" for index in range(layers)]
    expect("config.mini-a-defaults.types", derived_types, tag="config")
    expect("config.mini-a-defaults.thetas", [0.0 if kind == "full_attention" else 500000.0 for kind in derived_types], tag="config")
    expect("config.mini-a-rope-param.types", derived_types, tag="config")
    expect("config.mini-a-rope-param.thetas", [0.0 if kind == "full_attention" else 250000.0 for kind in derived_types], tag="config")
    for name, code in QUANT_ERROR_CODES.items():
        expect(f"error.quant.{name}", code, tag="config")
    for cfg in ref.CONFIGS.values():
        fixture = ref.quant_fixture(cfg)
        expect(f"quant.{cfg.name}.group_size", fixture["group_size"], tag="config")
        expect(f"quant.{cfg.name}.mode", fixture["mode"], tag="config")
        expect(f"quant.{cfg.name}.bits", fixture["bits"], tag="config")
        overrides = sorted(k for k in fixture if k not in ("bits", "group_size", "mode"))
        expect(f"quant.{cfg.name}.override_count", len(overrides), tag="config")
        expect(f"quant.{cfg.name}.overrides", overrides, tag="config")
    real = json.loads((ROOT / "xinfer/glimmer.json").read_text())
    text_cfg = real["text_config"]
    expect("real.config.layers", text_cfg["num_hidden_layers"], tag="config")
    expect("real.config.hidden", text_cfg["hidden_size"], tag="config")
    expect("real.config.layer0", text_cfg["layer_types"][0], tag="config")
    expect("real.config.layer3", text_cfg["layer_types"][3], tag="config")
    expect("real.config.theta3", float(text_cfg["layer_rope_theta"][3]), 0.0, 0.0, tag="config")
    expect("real.config.eps", float(text_cfg["rms_norm_eps"]), 0.0, 0.0, tag="config")
    expect("real.config.post_eps", float(text_cfg["post_norm_eps"]), 0.0, 0.0, tag="config")
    quant_real = real["quantization"]
    real_overrides = sorted(k for k in quant_real if k not in ("bits", "group_size", "mode"))
    expect("real.quant.bits", quant_real["bits"], tag="config")
    expect("real.quant.group_size", quant_real["group_size"], tag="config")
    expect("real.quant.override_count", len(real_overrides), tag="config")
    expect("real.quant.embed_bits", quant_real["language_model.model.embed_tokens"]["bits"], tag="config")
    expect("real.quant.head_bits", quant_real["language_model.lm_head"]["bits"], tag="config")

    # sanitize
    expect("sanitize.rules_names", ["b", "language_model.lm_head.c", "language_model.model.a", "other.d"], tag="sanitize")
    expect("sanitize.rules_dropped", True, tag="sanitize")
    expect("sanitize.duplicate", "weight-duplicate:x", tag="sanitize")
    for cfg in ref.CONFIGS.values():
        canonical_modules = ref.quant_modules(cfg)
        canonical_keys = []
        for module in canonical_modules:
            canonical_keys += [module + ".weight", module + ".scales", module + ".biases"]
        for i in range(len(cfg.layers)):
            for suffix in ("input_layernorm", "post_attention_layernorm", "pre_feedforward_layernorm", "post_feedforward_layernorm"):
                canonical_keys.append(f"language_model.model.layers.{i}.{suffix}.weight")
        canonical_keys.append("language_model.model.norm.weight")
        canonical_keys.sort()
        expect(f"sanitize.{cfg.name}.keys", canonical_keys, tag="sanitize")
        expect(f"sanitize.{cfg.name}.raw_has_rotary", True, tag="sanitize")
        expect(f"sanitize.{cfg.name}.canon_has_rotary", False, tag="sanitize")
    expect("vision.mini-a.dropped", True, tag="sanitize")
    expect("vision.mini-a.valid", "weight-ok", tag="weight-map")
    expect("bf16.mini-a.valid", "weight-ok", tag="weight-map")
    expect("bf16.mini-a.cast_dtype", "f32", tag="weight-map")

    # weight map validation
    weight_errors = {
        "missing": "weight-missing:language_model.model.embed_tokens.biases",
        "extra": "weight-extra:language_model.extra.weight",
        "shape": "norm-shape:language_model.model.layers.0.input_layernorm.weight",
        "dtype": "norm-dtype:language_model.model.norm.weight",
        "qshape": "weight-shape:language_model.model.embed_tokens",
    }
    for kind, code in weight_errors.items():
        expect(f"error.weight.{kind}", code, tag="weight-map")
    expect("error.weight.bits", "quant-unknown:language_model.extra", tag="weight-map")
    expect("weight.mini-a.valid", "weight-ok", tag="weight-map")
    expect("weight.mini-b.valid", "weight-ok", tag="weight-map")
    expect("layout.tensors", 2272, tag="layout")
    expect("layout.vision", 809, tag="layout")
    expect("layout.quant", 418, tag="layout")
    expect("layout.norms", 209, tag="layout")
    expect("layout.revision", "a1db109ecb5c61a0d95db69aa093311d5c7a0165", tag="layout")
    expect("pin.files", 13, tag="layout")
    expect("pin.shard_bytes", 20558746941, tag="layout")

    # traces and logits
    if dev == "gpu":
        rel, absolute = 2e-2, 5e-2
    else:
        rel, absolute = 2e-5, 2e-5
    trace_problems: dict[str, list[str]] = {}
    bf16_expected = reference(ref.CONFIGS["mini-a"], bf16=True)["cross"]
    expect("bf16.mini-a.cross.logits", bf16_expected["logits"], rel, absolute, tag="intermediates")
    for cfg in ref.CONFIGS.values():
        expected_all = reference(cfg)
        for tag, expected in expected_all.items():
            for name, expected_values in expected.items():
                key = f"trace.{cfg.name}.{tag}.{name}"
                expect(key, expected_values, rel, absolute, tag="intermediates")
            expect(f"forward.{cfg.name}.{tag}.logits", expected["logits"], rel, absolute, tag="intermediates")
            expect(f"logits.{cfg.name}.{tag}", expected["logits"], rel, absolute, tag="softcap")
    # argmax agreement where the reference margin exceeds twice the tolerance
    for cfg in ref.CONFIGS.values():
        expected_all = reference(cfg)
        for tag, expected in expected_all.items():
            key = f"forward.{cfg.name}.{tag}.logits"
            if key not in records or not isinstance(records[key], list):
                continue
            actual = records[key]
            ref_logits = expected["logits"]
            vocab = cfg.vocab
            seq = len(ref_logits) // vocab
            if len(actual) != len(ref_logits):
                continue
            for row in range(seq):
                ref_row = ref_logits[row * vocab:(row + 1) * vocab]
                act_row = actual[row * vocab:(row + 1) * vocab]
                top = sorted(range(vocab), key=lambda i: ref_row[i], reverse=True)[:2]
                margin = ref_row[top[0]] - ref_row[top[1]]
                tolerance = max(absolute, rel * abs(ref_row[top[0]]))
                if margin > 2 * tolerance and act_row[top[0]] < act_row[top[1]]:
                    problems.append(("intermediates", f"{key} token {row}: argmax mismatch with margin {margin}"))
                    break

    # classify trace keys by config layer kind so each named identity checks its traces
    def trace_identity(cfg_name: str, tag: str, name: str) -> str | None:
        cfg = ref.CONFIGS[cfg_name]
        if name == "embedding":
            return "embedding"
        if name.endswith(".normed") or name.endswith(".post_attn"):
            return "centered-rms"
        if name.endswith(".q") or name.endswith(".k"):
            return "qk-scale"
        if name.endswith(".v"):
            return "gated-gqa"
        if name.endswith(".gate"):
            return "gated-gqa"
        if name.endswith(".attn"):
            if name.startswith("layer"):
                index = int(name.split(".")[0][5:])
                return "sliding" if cfg.layers[index] == "sliding" else "full"
            return None
        if name.endswith(".swiglu"):
            return "swiglu"
        if name.endswith(".mlp") or name.endswith(".out"):
            return "residual"
        if name == "final_norm":
            return "final-norm"
        if name == "logits":
            return "softcap"
        return None

    identity_trace_keys: dict[str, set[str]] = {}
    for key in records:
        if key.startswith("trace."):
            parts = key.split(".")
            if len(parts) >= 4:
                cfg_name, tag = parts[1], parts[2]
                name = ".".join(parts[3:])
                if cfg_name in ref.CONFIGS and tag in SEQUENCES:
                    identity = trace_identity(cfg_name, tag, name)
                    if identity:
                        identity_trace_keys.setdefault(identity, set()).add(key)
                        if name.endswith(".q") or name.endswith(".k"):
                            identity_trace_keys.setdefault("selective-rope", set()).add(key)
                        if identity in ("sliding", "full"):
                            identity_trace_keys.setdefault("gated-gqa", set()).add(key)

    failing_trace_keys: dict[str, list[str]] = {}
    for tag, problem in problems:
        if tag == "intermediates" and problem.startswith("trace."):
            failing_trace_keys.setdefault(problem.split(" ", 1)[0], []).append(problem)

    identity_ok: dict[str, bool] = {}
    for identity in ["embedding", "centered-rms", "qk-scale", "selective-rope", "gated-gqa",
                     "sliding", "full", "swiglu", "residual", "final-norm", "softcap"]:
        keys = identity_trace_keys.get(identity, set())
        ok = bool(keys) and not any(k in failing_trace_keys for k in keys)
        identity_ok[identity] = ok
        if not ok and not keys:
            problems.append((f"identity:{identity}", "no matching trace"))
    intermediates_problems = [p for t, p in problems if t in ("intermediates", "softcap") and (p.startswith("trace.") or "logits" in p or "argmax" in p or p.startswith("missing"))]
    identity_ok["intermediates"] = not intermediates_problems and all(
        any(key.startswith(f"trace.{cfg.name}.") for key in records) for cfg in ref.CONFIGS.values())

    for tag, identity in (("config", "config"), ("sanitize", "sanitize"), ("weight-map", "weight-map")):
        identity_ok[identity] = not any(t == tag for t, _ in problems)
    if dev == "gpu":
        reduced = all(identity_ok.values())
        print(f"2/metal/reduced-graph {'passed' if reduced else 'FAILED'}")
        identity_ok = {"reduced-graph": reduced}
    else:
        for identity in ["config", "weight-map", "sanitize", "embedding", "centered-rms", "qk-scale",
                         "selective-rope", "gated-gqa", "sliding", "full", "swiglu", "residual",
                         "final-norm", "softcap", "intermediates"]:
            ok = identity_ok.get(identity, False)
            print(f"2/synthetic/{identity} {'passed' if ok else 'FAILED'}")

    structural_tags = {"config", "sanitize", "weight-map"}
    other_problems = [(t, p) for t, p in problems if t not in ("intermediates", "softcap") or not (p.startswith("trace.") or "logits" in p)]
    if other_problems or not all(identity_ok.values()):
        for t, p in problems:
            if t in ("config", "sanitize", "weight-map") or not identity_ok.get(t, True):
                print(f"FAIL [{t}] {p}")
        # print up to 20 failing intermediate diffs
        shown = 0
        for t, p in problems:
            if t not in ("config", "sanitize", "weight-map"):
                if shown < 20:
                    print(f"FAIL [{t}] {p}")
                    shown += 1
        print("oracle: FAILED")
        return 1
    print("oracle: all groups passed")
    return 0



def sealed_config(seed_hex: str) -> ref.Config:
    import hashlib
    digest = hashlib.sha256(("sealed:" + seed_hex).encode()).digest()
    hidden = [64, 128][digest[0] % 2]
    inter = [64, 128, 192][digest[1] % 3]
    heads_choices = []
    for heads in (2, 4, 8):
        for dim in (16, 32, 64):
            if heads * dim % 64 == 0:
                heads_choices.append((heads, dim))
    heads, dim = heads_choices[digest[2] % len(heads_choices)]
    kv = [k for k in (1, 2, 4) if k <= heads and heads % k == 0][digest[3] % len([k for k in (1, 2, 4) if k <= heads and heads % k == 0])]
    vocab = 16 + digest[4] % 25
    count = 2 + digest[5] % 3
    window = 1 + digest[6] % 5
    layers, thetas = [], []
    for i in range(count):
        is_full = digest[7 + i] % 3 == 0
        if i == 0:
            is_full = False
        if i == count - 1 and "full" not in layers:
            is_full = True
        layers.append("full" if is_full else "sliding")
        thetas.append(0 if is_full else 500000)
    return ref.Config("sealed", hidden, inter, heads, kv, dim, vocab, layers, thetas,
                      window, 1e-5, 1e-8, 3.87, 0.19611613513818404, 20.0)


def sealed_prepare(directory: Path, seed_hex: str) -> None:
    cfg = sealed_config(seed_hex)
    ref.export(cfg, SEED, directory)


def sealed_check(actual_path: Path, dev: str, seed_hex: str) -> int:
    cfg = sealed_config(seed_hex)
    weights = ref.build_weights(cfg, SEED)
    expected = ref.forward(cfg, weights, SEQUENCES["cross"])
    records = {}
    for line in actual_path.read_text().splitlines():
        name, sep, raw = line.partition(" ")
        if sep:
            records[name] = json.loads(raw)
    rel, absolute = (2e-2, 5e-2) if dev == "gpu" else (5e-4, 2e-4)
    failures = []
    for name, values in expected.items():
        key = f"trace.sealed.cross.{name}"
        if key not in records:
            failures.append(f"missing {key}")
            continue
        floor = absolute
        if dev == "gpu":
            scale = max((abs(v) for v in values), default=0.0)
            floor = max(absolute, 5e-3 * scale)
        problem = close(records[key], values, rel, floor, key)
        if problem:
            failures.append(problem)
    if "forward.sealed.cross.logits" not in records:
        failures.append("missing forward logits")
    else:
        floor = absolute
        if dev == "gpu":
            scale = max((abs(v) for v in expected["logits"]), default=0.0)
            floor = max(absolute, 5e-3 * scale)
        problem = close(records["forward.sealed.cross.logits"], expected["logits"], rel, floor, "forward.logits")
        if problem:
            failures.append(problem)
        actual_logits = records["forward.sealed.cross.logits"]
        ref_logits = expected["logits"]
        vocab = cfg.vocab
        seq = len(ref_logits) // vocab
        if isinstance(actual_logits, list) and len(actual_logits) == len(ref_logits):
            for row in range(seq):
                ref_row = ref_logits[row * vocab:(row + 1) * vocab]
                act_row = actual_logits[row * vocab:(row + 1) * vocab]
                top = sorted(range(vocab), key=lambda i: ref_row[i], reverse=True)[:2]
                margin = ref_row[top[0]] - ref_row[top[1]]
                tolerance = max(floor, rel * abs(ref_row[top[0]]))
                if margin > 2 * tolerance and act_row[top[0]] < act_row[top[1]]:
                    failures.append(f"forward.logits token {row}: argmax mismatch with margin {margin}")
                    break
    if failures:
        for f in failures[:10]:
            print("FAIL", f)
        print(f"2/{'metal' if dev == 'gpu' else 'synthetic'}/sealed-shapes FAILED")
        return 1
    print(f"2/{'metal' if dev == 'gpu' else 'synthetic'}/sealed-shapes passed")
    return 0

def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "prepare":
        prepare(Path(sys.argv[2]))
        return 0
    if len(sys.argv) == 4 and sys.argv[1] == "check":
        return check(Path(sys.argv[2]), sys.argv[3])
    if len(sys.argv) == 4 and sys.argv[1] == "sealed-prepare":
        sealed_prepare(Path(sys.argv[2]), sys.argv[3])
        return 0
    if len(sys.argv) == 5 and sys.argv[1] == "sealed-check":
        return sealed_check(Path(sys.argv[2]), sys.argv[3], sys.argv[4])
    print("usage: stage2_oracle.py prepare DIR | check ACTUAL cpu|gpu | sealed-prepare DIR SEED | sealed-check ACTUAL cpu|gpu SEED", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
