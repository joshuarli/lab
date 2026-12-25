"""Independent scalar oracle for the XINF-1 tensor substrate checks.

Tooling only: never runs inside candidate execution. `prepare DIR` writes synthetic safetensors fixtures.
`check ACTUAL DEVICE` compares the exact JSON lines printed by stage1.xsh against scalar references.
"""

from __future__ import annotations

import json
import math
import struct
import sys
from fractions import Fraction
from pathlib import Path

F16 = struct.Struct("<e")


def codes_for(index: int, bits: int) -> list[int]:
    mask = (1 << bits) - 1
    return [(i * 37 + index * 11 + 5) & mask for i in range(64)]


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


def row_codes(row: int, groups: int, bits: int) -> list[int]:
    out = []
    for g in range(groups):
        out.extend(codes_for(row * groups + g, bits))
    return out


def packed_rows(rows: int, groups: int, bits: int) -> list[int]:
    out = []
    for row in range(rows):
        out.extend(pack_codes(row_codes(row, groups, bits), bits))
    return out


def scales(rows: int, groups: int) -> list[float]:
    return [0.00390625 if g % 2 == 0 else 0.001953125 for _ in range(rows) for g in range(groups)]


def biases(rows: int, groups: int) -> list[float]:
    return [-0.125 if g % 2 == 0 else 0.25 for _ in range(rows) for g in range(groups)]


def dequant(rows: int, groups: int, bits: int) -> list[float]:
    out = []
    for row in range(rows):
        codes = row_codes(row, groups, bits)
        for g in range(groups):
            scale = Fraction(1, 256) if g % 2 == 0 else Fraction(1, 512)
            bias = Fraction(-1, 8) if g % 2 == 0 else Fraction(1, 4)
            for code in codes[g * 64:(g + 1) * 64]:
                out.append(float(code * scale + bias))
    return out


def qmm(rows: int, cols: int, bits: int, xs: list[int]) -> list[float]:
    groups = cols // 64
    out = []
    for row in range(rows):
        codes = row_codes(row, groups, bits)
        total = Fraction(0)
        for c in range(cols):
            g = c // 64
            scale = Fraction(1, 256) if g % 2 == 0 else Fraction(1, 512)
            bias = Fraction(-1, 8) if g % 2 == 0 else Fraction(1, 4)
            total += xs[c] * (codes[c] * scale + bias)
        out.append(float(total))
    return out


def f32(value: float) -> float:
    return struct.unpack("<f", struct.pack("<f", value))[0]


def expect_device(dev: str) -> dict[str, object]:
    e: dict[str, object] = {}
    # handles
    e["handles_read"] = [1.0, 0.0, 2.0, 3.0]
    e["handles_alias_closed"] = "tensor-closed"
    e["handles_double_close"] = "tensor-closed"
    e["handles_scope_closed"] = "tensor-closed"
    e["handles_distinct"] = "distinct"
    # shape and dtype
    e["shape_rank32_shape"] = [1] * 32
    e["shape_rank32_read"] = [42.0]
    e["shape_rank32_dtype"] = "f32"
    e["shape_rank32_device"] = dev
    e["shape_rank33"] = "tensor-rank"
    e["shape_zero"] = "tensor-shape"
    e["shape_negative"] = "tensor-shape"
    e["shape_overflow"] = "tensor-size"
    e["shape_count"] = "tensor-count"
    e["shape_nonfinite"] = "tensor-nonfinite"
    e["shape_device"] = "tensor-device"
    e["dtype_u32_pending"] = "tensor-pending"
    e["dtype_u32_shape"] = [2]
    e["dtype_u32_read"] = [1, 4294967295]
    e["dtype_u32_name"] = "u32"
    e["dtype_u32_device"] = dev
    e["dtype_astype_f32"] = [1.0, f32(4294967295.0)]
    e["dtype_u32_neg"] = "tensor-buffer"
    e["dtype_u32_over"] = "tensor-buffer"
    e["dtype_f16_le"] = [1.5]
    e["dtype_bf16_le"] = [1.5]
    e["dtype_le_count"] = "tensor-count"
    e["dtype_le_dtype"] = "tensor-dtype"
    e["dtype_le_unaligned"] = "loaded"
    e["dtype_le_unaligned_values"] = [1.5, -2.5]
    # lazy evaluation
    e["lazy_pending"] = "tensor-pending"
    e["lazy_chain"] = [-1.0, -8.0, 6.0, -6.0]
    e["lazy_double_eval"] = [-1.0, -8.0, 6.0, -6.0]
    e["lazy_pending_u32"] = "tensor-pending"
    e["lazy_u32_add"] = [8, 10]
    e["errors_recover"] = "[7.0]"
    # streams
    e["streams_stable"] = "stable"
    e["streams_values"] = [2.0, 4.0, 6.0]
    # linear algebra and shape operations
    e["matmul_shape"] = [2, 2]
    e["matmul_values"] = [58.0, 64.0, 139.0, 154.0]
    e["reshape_values"] = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    e["reshape_infer_shape"] = [6]
    e["reshape_infer_values"] = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    e["reshape_bad"] = "tensor-shape"
    e["reshape_two_infer"] = "tensor-shape"
    e["transpose_values"] = [1.0, 4.0, 2.0, 5.0, 3.0, 6.0]
    e["transpose_bad"] = "tensor-axis"
    e["broadcast_values"] = [1.0, 2.0, 3.0, 1.0, 2.0, 3.0]
    e["broadcast_bad"] = "tensor-shape"
    e["slice_shape"] = [2, 2]
    e["slice_values"] = [1.0, 2.0, 4.0, 5.0]
    e["slice_bad"] = "tensor-slice"
    e["concat_shape"] = [2, 4]
    e["concat_values"] = [1.0, 2.0, 5.0, 6.0, 3.0, 4.0, 7.0, 8.0]
    e["concat_bad"] = "tensor-mismatch"
    e["sum_values"] = [6.0, 15.0]
    e["max_values"] = [4.0, 5.0, 6.0]
    e["argmax_shape"] = [2]
    e["argmax_dtype"] = "u32"
    e["argmax_values"] = [2, 2]
    e["rank0_sum_shape"] = []
    e["rank0_sum"] = [2.0]
    e["rank0_max_shape"] = []
    e["rank0_max"] = [2.25]
    e["rank0_argmax_shape"] = []
    e["rank0_argmax"] = [2]
    # elementwise
    e["div_values"] = [0.125, -0.16666667, 0.25, -0.3]
    e["div_by_zero"] = "tensor-nonfinite"
    e["unary_negative"] = [-0.25, 0.5, -1.0, 1.5]
    e["unary_sigmoid"] = [1.0 / (1.0 + math.exp(-x)) for x in [0.25, -0.5, 1.0, -1.5]]
    e["unary_exp"] = [math.exp(x) for x in [0.25, -0.5, 1.0, -1.5]]
    e["unary_log"] = [math.log(x) for x in [2.0, 3.0, 4.0, 5.0]]
    e["unary_sqrt"] = [math.sqrt(x) for x in [2.0, 3.0, 4.0, 5.0]]
    e["unary_tanh"] = [math.tanh(x) for x in [0.25, -0.5, 1.0, -1.5]]
    e["astype_f16_roundtrip"] = [F16.unpack(F16.pack(0.1))[0], -96.0]
    e["shape_mismatch_add"] = "tensor-mismatch"
    e["dtype_mismatch_add"] = "tensor-dtype"
    if dev == "gpu":
        e["device_mismatch_add"] = "tensor-device"
    # quantized
    for bits in (4, 5, 6):
        e[f"affine{bits}_deq_shape"] = [2, 128]
        e[f"affine{bits}_deq"] = dequant(2, 2, bits)
        xs = [(i % 7) - 3 for i in range(128)]
        e[f"affine{bits}_mm_shape"] = [1, 2]
        e[f"affine{bits}_mm"] = qmm(2, 128, bits, xs)
    e["quant_bits_bad"] = "tensor-shape"
    e["quant_mode_bad"] = "tensor-mode"
    e["quant_activation_dtype"] = "tensor-dtype"
    e["production_6656"] = qmm(1, 6656, 5, [(i % 5) - 2 for i in range(6656)])
    e["production_19968"] = qmm(1, 19968, 6, [(i % 5) - 2 for i in range(19968)])
    # safetensors
    e["st_keys_len"] = [2]
    e["st_names"] = '["a","b"]'
    e["st_a_dtype"] = "f32"
    e["st_a_shape"] = [2, 2]
    e["st_a_values"] = [1.0, -2.5, 3.25, 0.5]
    e["st_b_dtype"] = "u32"
    e["st_b_shape"] = [3]
    e["st_b_values"] = [0, 7, 4294967295]
    e["st_valid_empty_range_names"] = '["a","empty"]'
    for bad in ("bad-truncated.safetensors", "bad-header-len.safetensors", "bad-json.safetensors",
                "bad-offset.safetensors", "bad-dtype.safetensors", "bad-size.safetensors",
                "bad-overlap.safetensors", "bad-hole.safetensors", "bad-trailing.safetensors",
                "bad-duplicate.safetensors", "empty.safetensors",
                "bad-header-bounds.safetensors", "missing.safetensors"):
        e["st_" + bad] = "tensor-op"
    return e


FLOAT_CASES = {
    "unary_sigmoid", "unary_exp", "unary_log", "unary_sqrt", "unary_tanh", "div_values",
    "dtype_astype_f32", "astype_f16_roundtrip", "unary_negative", "lazy_chain",
}


def groups_for(dev: str) -> dict[str, list[str]]:
    expected = expect_device(dev)
    malformed = {k for k in expected if k.startswith("st_") and ("bad-" in k or k in {"st_empty.safetensors", "st_missing.safetensors"})}
    if dev == "cpu":
        names = {
            "handles": [k for k in expected if k.startswith("handles_")],
            "shape-dtype": [k for k in expected if k.startswith(("shape_", "dtype_", "reshape_", "transpose_", "broadcast_", "slice_shape", "concat_shape", "argmax_shape", "argmax_dtype", "rank0_", "matmul_shape"))],
            "errors": [k for k in expected if k in {"shape_rank33", "shape_zero", "shape_negative", "shape_overflow", "shape_count", "shape_nonfinite", "shape_device", "dtype_u32_neg", "dtype_u32_over", "dtype_le_count", "dtype_le_dtype", "reshape_bad", "reshape_two_infer", "transpose_bad", "broadcast_bad", "slice_bad", "concat_bad", "shape_mismatch_add", "dtype_mismatch_add", "quant_bits_bad", "quant_mode_bad", "quant_activation_dtype", "errors_recover", "div_by_zero"}],
            "lazy-eval": [k for k in expected if k.startswith("lazy_") or k in {"errors_recover", "matmul_values", "reshape_values", "reshape_infer_shape", "reshape_infer_values", "transpose_values", "broadcast_values", "slice_values", "concat_values", "sum_values", "max_values", "argmax_values", "rank0_sum", "rank0_max", "rank0_argmax", "dtype_le_unaligned", "dtype_le_unaligned_values", "div_values", "unary_negative", "unary_sigmoid", "unary_exp", "unary_log", "unary_sqrt", "unary_tanh", "astype_f16_roundtrip"}],
            "streams": [k for k in expected if k.startswith("streams_") or k in {"shape_rank32_device", "dtype_u32_device"}],
            "safetensors": [k for k in expected if k.startswith("st_") and k not in malformed],
            "malformed-shards": [k for k in expected if k in malformed],
            "affine4": [k for k in expected if k.startswith("affine4_")],
            "affine5": [k for k in expected if k.startswith("affine5_") or k == "production_6656"],
            "affine6": [k for k in expected if k.startswith("affine6_") or k == "production_19968"],
        }
    else:
        names = {
            "handles": [k for k in expected if k.startswith("handles_")],
            "streams": [k for k in expected if not k.startswith(("handles_", "affine4_", "affine5_", "affine6_")) and k not in {"production_6656", "production_19968", "shape_mismatch_add", "dtype_mismatch_add", "matmul_shape", "matmul_values"}],
            "affine4": [k for k in expected if k.startswith("affine4_")],
            "affine5": [k for k in expected if k.startswith("affine5_")],
            "affine6": [k for k in expected if k.startswith("affine6_")],
            "production-shapes": [k for k in expected if k in {"production_6656", "production_19968", "shape_mismatch_add", "dtype_mismatch_add", "matmul_shape", "matmul_values"}],
        }
    assigned = {name for items in names.values() for name in items}
    missing = set(expected) - assigned
    if missing:
        raise SystemExit(f"oracle bug: unassigned cases {sorted(missing)}")
    return names


def write_safetensors(path: Path, header: dict, payload: bytes) -> None:
    raw = json.dumps(header, separators=(",", ":")).encode()
    while len(raw) % 8:
        raw += b" "
    path.write_bytes(struct.pack("<Q", len(raw)) + raw + payload)


def prepare(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    a = [1.0, -2.5, 3.25, 0.5]
    b = [0, 7, 4294967295]
    payload = struct.pack("<4f", *a) + struct.pack("<3I", *b)
    good_header = {
        "a": {"dtype": "F32", "shape": [2, 2], "data_offsets": [0, 16]},
        "b": {"dtype": "U32", "shape": [3], "data_offsets": [16, 28]},
    }
    write_safetensors(directory / "valid.safetensors", good_header, payload)
    write_safetensors(directory / "bad-truncated.safetensors", good_header, payload[:-4])
    (directory / "bad-header-len.safetensors").write_bytes(struct.pack("<Q", 100000) + b"{}")
    (directory / "bad-header-bounds.safetensors").write_bytes(struct.pack("<Q", 1000) + payload[:12])
    raw = b"{not json"
    (directory / "bad-json.safetensors").write_bytes(struct.pack("<Q", len(raw)) + raw)
    write_safetensors(directory / "bad-offset.safetensors", {
        "a": {"dtype": "F32", "shape": [2, 2], "data_offsets": [0, 16]},
        "b": {"dtype": "U32", "shape": [3], "data_offsets": [16, 200]},
    }, payload)
    write_safetensors(directory / "bad-dtype.safetensors", {
        "a": {"dtype": "F99", "shape": [2, 2], "data_offsets": [0, 16]},
    }, payload[:16])
    write_safetensors(directory / "bad-size.safetensors", {
        "a": {"dtype": "F32", "shape": [2, 2], "data_offsets": [0, 8]},
    }, payload[:16])
    write_safetensors(directory / "bad-overlap.safetensors", {
        "a": {"dtype": "F32", "shape": [2, 2], "data_offsets": [0, 16]},
        "b": {"dtype": "U32", "shape": [3], "data_offsets": [8, 20]},
    }, payload[:20])
    write_safetensors(directory / "bad-hole.safetensors", {
        "a": {"dtype": "F32", "shape": [2, 2], "data_offsets": [0, 16]},
        "b": {"dtype": "F32", "shape": [2, 1], "data_offsets": [20, 28]},
    }, payload[:16] + b"\0\0\0\0" + payload[:8])
    write_safetensors(directory / "bad-trailing.safetensors", {
        "a": {"dtype": "F32", "shape": [2, 2], "data_offsets": [0, 16]},
    }, payload[:20])
    write_safetensors(directory / "valid-empty-range.safetensors", {
        "empty": {"dtype": "F32", "shape": [0], "data_offsets": [8, 8]},
        "a": {"dtype": "F32", "shape": [2, 2], "data_offsets": [0, 16]},
    }, payload[:16])
    raw_dup = b'{"a":{"dtype":"F32","shape":[2,2],"data_offsets":[0,16]},"a":{"dtype":"F32","shape":[2,2],"data_offsets":[0,16]}}'
    while len(raw_dup) % 8:
        raw_dup += b" "
    (directory / "bad-duplicate.safetensors").write_bytes(struct.pack("<Q", len(raw_dup)) + raw_dup + payload[:16])
    (directory / "empty.safetensors").write_bytes(b"")


def close(actual: object, expected: object, rel: float, absolute: float, path: str) -> str | None:
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            return f"{path}: shape/length {actual!r} != {expected!r}"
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
    expected = expect_device(dev)
    values: dict[str, object] = {}
    for line in actual_path.read_text().splitlines():
        if not line.strip():
            continue
        name, sep, raw = line.partition(" ")
        if not sep:
            print(f"malformed row: {line[:120]}")
            return 1
        value = json.loads(raw)
        if name in values:
            print(f"duplicate case {name}")
            return 1
        values[name] = value
    missing = set(expected) - set(values)
    extra = set(values) - set(expected)
    failed = False
    if missing:
        print("missing cases:", sorted(missing))
        failed = True
    if extra:
        print("unexpected cases:", sorted(extra))
        failed = True
    groups = groups_for(dev)
    problems: dict[str, list[str]] = {}
    for name in sorted(set(expected) & set(values)):
        rel, absolute = (1e-5, 1e-6) if name in FLOAT_CASES else (0.0, 0.0)
        if name in ("unary_log", "unary_exp", "unary_sigmoid", "unary_tanh", "unary_sqrt"):
            rel, absolute = 1e-5, 1e-6
        if name == "div_values":
            rel, absolute = 1e-5, 1e-6
        if name == "astype_f16_roundtrip":
            rel, absolute = 1e-7, 0.0
        problem = close(values[name], expected[name], rel, absolute, name)
        if problem:
            for group, names in groups.items():
                if name in names:
                    problems.setdefault(group, []).append(problem)
                    break
    for group, items in groups.items():
        if any(item not in values for item in items):
            continue
        if group in problems:
            for p in problems[group]:
                print("FAIL", p)
            failed = True
        else:
            print(f"1/{'metal' if dev == 'gpu' else 'cpu'}/{group} passed")
    if failed:
        print("oracle: FAILED")
        return 1
    print("oracle: all groups passed")
    return 0


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "prepare":
        prepare(Path(sys.argv[2]))
        return 0
    if len(sys.argv) == 4 and sys.argv[1] == "check":
        return check(Path(sys.argv[2]), sys.argv[3])
    print("usage: stage1_oracle.py prepare DIR | check ACTUAL cpu|gpu", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
