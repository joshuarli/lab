#!/usr/bin/env python3
"""Pinned donor chunked-prefill equivalence probe (manual only).

usage: glimmer_real_chunk.py run OUT [MODEL] [META]
       glimmer_real_chunk.py compare DONOR_JSON TRANSCRIPT

run forwards the pinned prompts whole and in 32-token chunks with the vendored
oMLX model on the default device and writes the probe comparison JSON against
glimmer_real_receipts.json. compare checks an XSH chunked-32 transcript's
probe values against the donor's chunked-32 probes written by run.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "xinfer/native"))


def prompt_ids(tok, fixture, name):
    case = next(c for c in fixture["cases"] if c["name"] == name)
    body = json.loads(case["body"])
    kwargs = dict(tokenize=False, add_generation_prompt=True, current_date=fixture["current_date"])
    kwargs.update(body.get("chat_template_kwargs") or {})
    if body.get("tools") is not None:
        kwargs["tools"] = body["tools"]
    ids = list(tok.encode(tok.apply_chat_template(body["messages"], **kwargs), add_special_tokens=False))
    if case.get("forced_suffix") is not None:
        ids += list(tok.encode(case["forced_suffix"], add_special_tokens=False))
    return ids


def run(out: Path, model_dir: Path, meta: Path) -> None:
    import glimmer_real_reference as ref
    import mlx.core as mx
    from transformers import AutoTokenizer

    ref.verify_vendor()
    model, _, _ = ref.load(model_dir)
    lm = model.language_model
    tok = AutoTokenizer.from_pretrained(str(meta), local_files_only=True)
    fixture = json.loads((ROOT / "xinfer/fixtures/glimmer-real-cases.json").read_text())
    receipts = json.loads((ROOT / "xinfer/native/glimmer_real_receipts.json").read_text())
    probes = ref.probe_ids(202048)

    def chunked(ids):
        cache = lm.make_cache()
        out = None
        for start in range(0, len(ids), 32):
            out = lm(mx.array([ids[start:start + 32]], dtype=mx.int32), cache=cache).logits
            mx.eval(out)
        return out[0, out.shape[1] - 1].astype(mx.float32).tolist()

    def stats(row, ref_row):
        diffs = [abs(row[int(k)] - v) for k, v in ref_row["probes"].items()]
        top = max(abs(row[i] - v) for i, v in ref_row["top"])
        return {"probe_max": max(diffs), "probe_rms": (sum(d * d for d in diffs) / len(diffs)) ** 0.5,
                "top_max": top}

    result = {"chunk": 32, "probes": probes, "cases": {}}
    for name in ("hi", "window", "tools"):
        ids = prompt_ids(tok, fixture, name)
        chunk_row = chunked(ids)
        full_row = None
        if name != "tools":
            full = lm(mx.array([ids], dtype=mx.int32)).logits
            mx.eval(full)
            full_row = full[0, -1].astype(mx.float32).tolist()
        ref_row = receipts["cases"][name]["positions"][str(len(ids) - 1)]
        entry = {"tokens": len(ids), "chunked_vs_receipt": stats(chunk_row, ref_row)}
        if full_row is not None:
            entry["full_vs_receipt"] = stats(full_row, ref_row)
            entry["chunked_vs_full_max"] = max(abs(a - b) for a, b in zip(chunk_row, full_row))
        if name == "hi":
            cache = lm.make_cache()
            for start in range(0, len(ids), 32):
                lm(mx.array([ids[start:start + 32]], dtype=mx.int32), cache=cache)
                mx.eval([layer.state for layer in cache])
            warm = lm(mx.array([[ids[-1]]], dtype=mx.int32), cache=cache).logits
            mx.eval(warm)
            warm_row = warm[0, -1].astype(mx.float32).tolist()
            qa_ids = prompt_ids(tok, fixture, "qa")
            cold_row = chunked(ids + [qa_ids[-1]])
            entry["warm_vs_cold_chunked_max"] = max(abs(a - b) for a, b in zip(cold_row, warm_row))
        result["cases"][name] = entry
        print(name, json.dumps(entry), flush=True)
    out.write_text(json.dumps(result) + "\n")


def compare(donor_path: Path, transcript_path: Path) -> int:
    donor = json.loads(donor_path.read_text())
    records = {}
    for line in transcript_path.read_text().splitlines():
        name, _, raw = line.partition(" ")
        records[name] = json.loads(raw)
    failures = 0
    for name, entry in donor["cases"].items():
        rows = records.get("logits." + name, {})
        crow = rows.get(str(entry["tokens"] - 1))
        if crow is None:
            print(f"MISSING logits.{name}")
            failures += 1
            continue
        diffs = [abs(entry["probes"][i] - crow["probes"][str(i)]) for i in range(len(entry["probes"]))]
        worst = max(diffs)
        nonzero = sum(1 for d in diffs if d > 0.0)
        print(f"{name}: donor chunked32 vs xsh chunked32 probe_max={worst:.6f} nonzero={nonzero}")
        if worst != 0.0:
            failures += 1
    print(f"chunk-compare: {failures} cases differ")
    return 1 if failures else 0


def main() -> int:
    match sys.argv[1:]:
        case ["run", out] | ["run", out, _, _]:
            model = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / ".work/tmp/x6/model"
            meta = Path(sys.argv[4]) if len(sys.argv) > 4 else ROOT / ".work/tmp/x6/hf"
            run(Path(out), model, meta)
            return 0
        case ["compare", donor, transcript]:
            return compare(Path(donor), Path(transcript))
        case _:
            print(__doc__)
            return 2


if __name__ == "__main__":
    raise SystemExit(main())
