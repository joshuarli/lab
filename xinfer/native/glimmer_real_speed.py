#!/usr/bin/env python3
"""Time plain MLX on the pinned Glimmer checkpoint and compare an xinfer run with it (manual only).

usage: glimmer_real_speed.py cases OUT
       glimmer_real_speed.py mlx CASES OUT MODEL META {bf16,f32}
       glimmer_real_speed.py compare XINFER_JSONL MLX_JSON

The mlx arm is the pinned reference model with the same prompts and chunk sizes as
real_speed.xsh. f32 casts the unquantized parameters to FP32, as xinfer does; the packed
weights stay packed. compare checks the tokens and logits, then prints both speeds.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import time

CHUNKS = (64, 512)
DECODE = 32
FILLER = " The quick brown fox jumps over the lazy dog 0123456789."


def write_cases(out: Path, only: set[str] | None = None) -> None:
    cases = []
    for name, repeats in (("2k", 140), ("8k", 540), ("16k", 1080), ("32k", 2180), ("64k", 4365), ("128k", 8600)):
        if only is not None and name not in only:
            continue
        content = "Read this and reply with the last word:\n" + FILLER * repeats
        body = {"model": "Muse-Glimmer-1.5-30B-oQ4e", "messages": [{"role": "user", "content": content}],
                "chat_template_kwargs": {"enable_thinking": True, "preserve_thinking": True, "reasoning_effort": "low"}}
        entry = {"name": name, "body": json.dumps(body, separators=(",", ":"))}
        if name in ("16k", "32k", "64k"):
            entry["chunks"] = [64]
        if name == "128k":
            entry["chunks"] = [512]
        cases.append(entry)
    out.write_text(json.dumps({"current_date": "2026-12-25", "chunks": CHUNKS, "decode": DECODE, "cases": cases}))


def run_mlx(cases: Path, out: Path, model_dir: Path, meta: Path, precision: str) -> None:
    import mlx.core as mx
    from mlx.utils import tree_flatten, tree_map
    from transformers import AutoTokenizer

    import glimmer_real_reference as reference

    reference.verify_vendor()
    # Chunked prefill concatenates KV caches of growing size, so freed buffers no longer fit the
    # next allocation and MLX's free-buffer cache accumulates toward the device memory limit (a
    # 128K prefill on a 48 GB host reached 55 GB footprint). Bound it to the same 2 GiB limit the
    # xinfer substrate applies, so both arms keep the same live set.
    mx.set_cache_limit(2 * 1024 ** 3)
    tok = AutoTokenizer.from_pretrained(str(meta), local_files_only=True)
    fixture = json.loads(cases.read_text())
    probes = reference.probe_ids(202048)
    model, load_seconds, _ = reference.load(model_dir)
    if precision == "f32":
        model.update(tree_map(lambda x: x.astype(mx.float32) if x.dtype == mx.bfloat16 else x, model.parameters()))
        mx.eval(model.parameters())
    language = model.language_model
    size = sum(value.nbytes for _, value in tree_flatten(model.parameters()))
    result = {"precision": precision, "load_ms": round(load_seconds * 1000), "weight_bytes": size, "probes": probes, "cases": {}}
    for case in fixture["cases"]:
        body = json.loads(case["body"])
        text = tok.apply_chat_template(body["messages"], tokenize=False, add_generation_prompt=True,
                                       current_date=fixture["current_date"], **body["chat_template_kwargs"])
        ids = list(tok.encode(text, add_special_tokens=False))
        digest = hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()
        for chunk in case.get("chunks", fixture["chunks"]):
            cache = language.make_cache()
            started = time.perf_counter()
            for start in range(0, len(ids), chunk):
                logits = language(mx.array([ids[start:start + chunk]], dtype=mx.int32), cache=cache).logits
                if start + chunk < len(ids):
                    mx.eval([layer.state for layer in cache])
            row = logits[0, -1].astype(mx.float32)
            mx.eval(row)
            prefill = time.perf_counter() - started
            receipt = reference.row_receipt(row.tolist(), probes)
            tokens = []
            started = time.perf_counter()
            for _ in range(fixture["decode"]):
                token = int(mx.argmax(row).item())
                tokens.append(token)
                row = language(mx.array([[token]], dtype=mx.int32), cache=cache).logits[0, -1].astype(mx.float32)
                mx.eval(row)
            decode = time.perf_counter() - started
            result["cases"][f"{case['name']}/{chunk}"] = {
                "prompt_tokens": len(ids), "prompt_sha256": digest, "prefill_ms": round(prefill * 1000),
                "decode_ms": round(decode * 1000), "tokens": tokens, "last": receipt}
            print(case["name"], chunk, round(prefill, 2), round(decode, 2), flush=True)
    result["peak_bytes"] = mx.get_peak_memory()
    out.write_text(json.dumps(result) + "\n")


def compare(xinfer: Path, mlx: Path) -> int:
    rows = dict(line.split(" ", 1) for line in xinfer.read_text().splitlines())
    ours = {name[5:]: json.loads(value) for name, value in rows.items() if name.startswith("case.")}
    theirs = json.loads(mlx.read_text())
    failures = 0
    if ours.keys() != theirs["cases"].keys():
        print("different cases:", sorted(ours), sorted(theirs["cases"]))
        return 1
    print(f"load ms: xinfer {rows['load_ms']}, mlx {theirs['load_ms']}")
    print("case | same prompt | same argmax | same tokens | largest logit difference | prefill tok/s, xinfer and mlx | decode tok/s, xinfer and mlx")
    for name, a in ours.items():
        b = theirs["cases"][name]
        prompt = a["prompt_tokens"] == b["prompt_tokens"] and a["prompt_sha256"] == b["prompt_sha256"]
        argmax = a["last"]["argmax"] == b["last"]["argmax"]
        gaps = [(abs(a["last"]["probes"][key] - value), max(2e-2, 2e-2 * abs(value))) for key, value in b["last"]["probes"].items()]
        same = 0
        for left, right in zip(a["tokens"], b["tokens"]):
            if left != right:
                break
            same += 1
        failures += not (prompt and argmax and all(gap <= limit for gap, limit in gaps))
        rate = [f"{1000 * count / arm[key]:.1f}" for key, count in (("prefill_ms", b["prompt_tokens"]), ("decode_ms", len(b["tokens"]))) for arm in (a, b)]
        print(f"{name} | {prompt} | {argmax} | {same} of {len(b['tokens'])} | {max(gap for gap, _ in gaps):.3f} | {rate[0]} {rate[1]} | {rate[2]} {rate[3]}")
    return int(failures > 0)


def main() -> int:
    match sys.argv[1:]:
        case ["cases", out]:
            write_cases(Path(out))
        case ["cases", out, only]:
            write_cases(Path(out), {name.strip() for name in only.split(",") if name.strip()})
        case ["mlx", cases, out, model, meta, ("bf16" | "f32") as precision]:
            run_mlx(Path(cases), Path(out), Path(model), Path(meta), precision)
        case ["compare", xinfer, mlx]:
            return compare(Path(xinfer), Path(mlx))
        case _:
            print(__doc__)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
