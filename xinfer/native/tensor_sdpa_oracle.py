#!/usr/bin/env python3
"""Oracle for the generic tensor.sdpa_windowed primitive checks (XINF-1 substrate).

usage: tensor_sdpa_oracle.py gen CASES_JSON
       tensor_sdpa_oracle.py check CASES_JSON ACTUAL_JSONL

gen writes small deterministic shapes and vectors; check compares the XSH
additive-mask reference (tensor.sdpa with an explicit causal window mask) and
windowed-causal (tensor.sdpa_windowed) outputs against an independent scalar
softmax reference, and validates error codes for malformed inputs.
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

VALID = [
    # name, heads, kv_heads, tq, tkv, dim, window, scale_override
    ("w_full", 2, 2, 3, 3, 4, 3, None),
    ("w_gt_len", 2, 1, 2, 5, 4, 8, None),
    ("w_one", 1, 1, 3, 3, 4, 1, None),
    ("w_boundary", 2, 1, 2, 6, 4, 4, None),
    ("w_decode", 2, 2, 1, 7, 4, 3, None),
    ("w_gqa", 4, 2, 4, 7, 8, 5, None),
    ("w_dim2", 2, 1, 5, 9, 2, 2, None),
    ("w_across", 2, 1, 3, 8, 4, 4, 0.375),
    ("w_last", 2, 1, 3, 8, 4, 8, None),
    ("w_big_window", 2, 1, 3, 8, 4, 9, None),
    ("w_unbounded", 2, 1, 5, 9, 4, -1, None),
    ("w_unbounded_small_q", 2, 1, 5, 137, 4, -1, None),
    ("w_unbounded_wide", 4, 2, 5, 211, 8, -1, None),
]

INVALID = [
    ("window_zero", 2, 1, 2, 4, 4, 0, 1.0, "tensor-shape"),
    ("window_negative", 2, 1, 2, 4, 4, -3, 1.0, "tensor-shape"),
    ("window_minus_two", 2, 1, 2, 4, 4, -2, 1.0, "tensor-shape"),
    ("heads_indivisible", 3, 2, 2, 4, 4, 2, 1.0, "tensor-shape"),
    ("keys_shorter", 2, 1, 5, 3, 4, 2, 1.0, "tensor-shape"),
    ("scale_nonfinite", 2, 1, 2, 4, 4, 2, 1.0e100, "tensor-nonfinite"),
]


def gen(path: Path) -> None:
    rng = random.Random(20261226)
    valid = []
    for name, heads, kv_heads, tq, tkv, dim, window, scale_override in VALID:
        q = [round(rng.uniform(-2.0, 2.0), 5) for _ in range(heads * tq * dim)]
        k = [round(rng.uniform(-2.0, 2.0), 5) for _ in range(kv_heads * tkv * dim)]
        v = [round(rng.uniform(-2.0, 2.0), 5) for _ in range(kv_heads * tkv * dim)]
        # Give out-of-window keys a large value so mask leaks are visible.
        if window >= 0:
            for j in range(kv_heads * tkv):
                pos = j % tkv
                if tkv - pos > window:
                    for d in range(dim):
                        v[j * dim + d] = 40.0 + d
        valid.append({
            "name": name, "heads": heads, "kv_heads": kv_heads, "tq": tq, "tkv": tkv,
            "dim": dim, "window": window, "scale": scale_override if scale_override is not None else dim ** -0.5,
            "q": q, "k": k, "v": v,
        })
    invalid = [
        {"name": name, "heads": heads, "kv_heads": kv_heads, "tq": tq, "tkv": tkv, "dim": dim,
         "window": window, "scale": scale}
        for name, heads, kv_heads, tq, tkv, dim, window, scale, _ in INVALID
    ]
    expected_codes = {name: code for name, _, _, _, _, _, _, _, code in INVALID}
    expected_codes["rank3"] = "tensor-rank"
    expected_codes["dtype_mismatch"] = "tensor-dtype"
    expected_codes["sdpa_mask_rank"] = "tensor-rank"
    expected_codes["sdpa_mask_shape"] = "tensor-shape"
    path.write_text(json.dumps({"valid": valid, "invalid": invalid, "expected_codes": expected_codes}))


def visible(aligned: int, j: int, window: int) -> bool:
    return j <= aligned and (window < 0 or aligned - j < window)


def reference(case: dict) -> list[float]:
    heads, kv_heads, tq, tkv, dim, window = (case[k] for k in ("heads", "kv_heads", "tq", "tkv", "dim", "window"))
    q, k, v, scale = case["q"], case["k"], case["v"], case["scale"]
    group = heads // kv_heads
    out = [0.0] * (heads * tq * dim)
    for h in range(heads):
        kvh = h // group
        for i in range(tq):
            aligned = tkv - tq + i
            scores = []
            for j in range(tkv):
                if not visible(aligned, j, window):
                    continue
                dot = 0.0
                for d in range(dim):
                    dot += q[(h * tq + i) * dim + d] * k[(kvh * tkv + j) * dim + d]
                scores.append((j, dot * scale))
            top = max(s for _, s in scores)
            exps = [(j, math.exp(s - top)) for j, s in scores]
            denom = sum(e for _, e in exps)
            for d in range(dim):
                acc = 0.0
                for j, e in exps:
                    acc += (e / denom) * v[(kvh * tkv + j) * dim + d]
                out[(h * tq + i) * dim + d] = acc
    return out


def max_diff(a: list[float], b: list[float]) -> tuple[float, float]:
    worst = 0.0
    scale = 0.0
    for x, y in zip(a, b):
        worst = max(worst, abs(x - y))
        scale = max(scale, abs(y))
    return worst, scale


def check(cases_path: Path, actual_path: Path) -> int:
    cases = json.loads(cases_path.read_text())
    records: dict[str, object] = {}
    for line in actual_path.read_text().splitlines():
        if not line.strip():
            continue
        name, _, raw = line.partition(" ")
        records[name] = json.loads(raw)
    problems: list[str] = []
    worst_ref = 0.0
    worst_pair = 0.0
    points = 0
    for case in cases["valid"]:
        name = case["name"]
        row = records.get("valid." + name)
        if row is None:
            problems.append(f"missing valid.{name}")
            continue
        ref = reference(case)
        add = row["additive"]
        win = row["windowed"]
        if len(add) != len(ref) or len(win) != len(ref):
            problems.append(f"{name}: length {len(add)}/{len(win)} != {len(ref)}")
            continue
        d_ref, scale = max_diff(add, ref)
        d_win_ref, _ = max_diff(win, ref)
        d_pair, _ = max_diff(win, add)
        worst_ref = max(worst_ref, d_ref, d_win_ref)
        worst_pair = max(worst_pair, d_pair)
        points += len(ref)
        limit = max(1e-5, 5e-5 * scale)
        if d_ref > limit or d_win_ref > limit:
            problems.append(f"{name}: reference diff additive={d_ref} windowed={d_win_ref} > {limit}")
        if d_pair > 1e-6:
            problems.append(f"{name}: windowed vs additive diff {d_pair} > 1e-6")
    for name, code in cases["expected_codes"].items():
        got = records.get("invalid." + name)
        if got != code:
            problems.append(f"invalid.{name}: {got!r} != {code!r}")
    for p in problems:
        print("FAIL", p)
    print(f"tensor-sdpa: {len(problems)} failures; {points} values; "
          f"max diff to scalar reference={worst_ref:.3e}; max windowed-additive pair diff={worst_pair:.3e}")
    return 1 if problems else 0


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "gen":
        gen(Path(sys.argv[2]))
        return 0
    if len(sys.argv) == 4 and sys.argv[1] == "check":
        return check(Path(sys.argv[2]), Path(sys.argv[3]))
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
