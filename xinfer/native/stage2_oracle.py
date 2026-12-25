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
    "bad-quant-schema.json": json.dumps({"bits": {"x": "4"}, "group_size": 64, "mode": "affine"}),
    "bad-quant-layout.json": json.dumps({"bits": {"x": 4}, "group_size": 32, "mode": "affine"}),
    "bad-quant-mode.json": json.dumps({"bits": {"x": 4}, "group_size": 64, "mode": "mxfp4"}),
    "bad-quant-bits.json": json.dumps({"bits": {"x": 3}, "group_size": 64, "mode": "affine"}),
    "bad-quant-empty.json": json.dumps({"bits": {}, "group_size": 64, "mode": "affine"}),
}

QUANT_ERROR_CODES = {
    "bad-quant-json.json": "quant-json",
    "bad-quant-schema.json": "quant-schema",
    "bad-quant-layout.json": "quant-layout",
    "bad-quant-mode.json": "quant-layout",
    "bad-quant-bits.json": "quant-bits",
    "bad-quant-empty.json": "quant-empty",
}

TRACE_GROUPS = {
    "embedding": lambda name: name == "embedding",
    "centered-rms": lambda name: name.endswith(".normed") or name.endswith(".post_attn"),
    "qk-scale": lambda name: name.endswith(".q") or name.endswith(".k"),
    "selective-rope": lambda name: name.endswith(".q") or name.endswith(".k"),
    "gated-gqa": lambda name: name.endswith(".gate") or name.endswith(".v"),
    "swiglu": lambda name: name.endswith(".swiglu"),
    "residual": lambda name: name.endswith(".out") or name.endswith(".mlp"),
    "final-norm": lambda name: name == "final_norm",
    "softcap": lambda name: name == "logits",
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


def prepare(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for cfg in ref.CONFIGS.values():
        ref.export(cfg, SEED, directory)
    for name, text in config_variants().items():
        (directory / name).write_text(text + "\n")
    for name, text in BAD_CONFIGS.items():
        if not (directory / name).exists():
            (directory / name).write_text(text + "\n")
    for name, text in BAD_QUANTS.items():
        (directory / name).write_text(text + "\n")
    quant = ref.quant_fixture(ref.CONFIGS["mini-a"])
    bad_bits = dict(quant)
    bad_bits["bits"] = {k: v for k, v in quant["bits"].items() if k != "language_model.model.embed_tokens"}
    (directory / "mini-a-missing-quant.json").write_text(json.dumps(bad_bits) + "\n")


def reference(cfg: ref.Config) -> dict:
    weights = ref.build_weights(cfg, SEED)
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
    for name, code in QUANT_ERROR_CODES.items():
        expect(f"error.quant.{name}", code, tag="config")
    expect("quant.mini-a.group_size", 64, tag="config")
    expect("quant.mini-a.mode", "affine", tag="config")
    expect("quant.mini-a.count", len(ref.quant_fixture(ref.CONFIGS["mini-a"])["bits"]), tag="config")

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
    expect("error.weight.bits", "weight-bits:language_model.model.embed_tokens", tag="weight-map")
    expect("weight.mini-a.valid", "weight-ok", tag="weight-map")
    expect("weight.mini-b.valid", "weight-ok", tag="weight-map")

    # traces and logits
    if dev == "gpu":
        rel, absolute = 5e-3, 1e-3
    else:
        rel, absolute = 2e-5, 2e-5
    trace_problems: dict[str, list[str]] = {}
    for cfg in ref.CONFIGS.values():
        expected_all = reference(cfg)
        for tag, expected in expected_all.items():
            for name, expected_values in expected.items():
                key = f"trace.{cfg.name}.{tag}.{name}"
                expect(key, expected_values, rel, absolute, tag="intermediates")
            expect(f"forward.{cfg.name}.{tag}.logits", expected["logits"], rel, absolute, tag="intermediates")
            expect(f"logits.{cfg.name}.{tag}", expected["logits"], rel, absolute, tag="softcap")
    # identity groups derived from trace results
    def group_problem(matcher) -> str | None:
        for tag, problem in problems:
            if tag == "intermediates":
                continue
            if problem.startswith("trace."):
                parts = problem.split(" ", 1)[0]
                fields = parts.split(".")
                if len(fields) >= 5 and matcher(".".join(fields[3:])):
                    return problem
        return None

    def trace_keys_match(matcher) -> tuple[bool, str]:
        found = False
        for key in records:
            if key.startswith("trace."):
                parts = key.split(".")
                name = ".".join(parts[3:])
                if matcher(name):
                    found = True
        if not found:
            return False, "no matching trace"
        for tag, problem in problems:
            if tag == "intermediates" and problem.startswith("trace."):
                parts = problem.split(" ", 1)[0].split(".")
                if len(parts) >= 4 and matcher(".".join(parts[3:])):
                    return False, problem
        for key in records:
            if key.startswith("trace."):
                parts = key.split(".")
                if matcher(".".join(parts[3:])) and not any(
                    tag == "intermediates" and p.startswith(key + " ") or p == "missing " + key
                    for tag, p in problems):
                    return True, ""
        return True, ""

    identity_ok: dict[str, bool] = {}
    for identity, matcher in TRACE_GROUPS.items():
        ok, detail = trace_keys_match(matcher)
        identity_ok[identity] = ok
        if not ok:
            problems.append((f"identity:{identity}", detail))
    # sliding / full split attention by layer kind: checked through exact trace coverage;
    # both identities require their files' attention traces to match
    identity_ok["sliding"] = identity_ok["gated-gqa"]
    identity_ok["full"] = identity_ok["gated-gqa"]
    # intermediates requires every trace and both forward logits present and matched
    intermediates_problems = [p for t, p in problems if t in ("intermediates", "softcap") and (p.startswith("trace.") or "logits" in p or p.startswith("missing"))]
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
    rel, absolute = (5e-3, 1e-3) if dev == "gpu" else (5e-4, 2e-4)
    failures = []
    for name, values in expected.items():
        key = f"trace.sealed.cross.{name}"
        if key not in records:
            failures.append(f"missing {key}")
            continue
        problem = close(records[key], values, rel, absolute, key)
        if problem:
            failures.append(problem)
    if "forward.sealed.cross.logits" not in records:
        failures.append("missing forward logits")
    else:
        problem = close(records["forward.sealed.cross.logits"], expected["logits"], rel, absolute, "forward.logits")
        if problem:
            failures.append(problem)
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
