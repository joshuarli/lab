#!/usr/bin/env python3
"""Pinned donor chunked-prefill equivalence probe (manual only).

usage: glimmer_real_chunk.py run OUT [MODEL] [META]
       glimmer_real_chunk.py compare DONOR_JSON XSH_JSON

run forwards the pinned `hi`, `window` and `tools` prompts whole and in 32-token
chunks with the vendored oMLX model on the default device. It writes OUT with, per
case, the prompt token ids, the 64 probe values of the donor chunked-32 row (and the
full row where forwarded whole), and the comparison against glimmer_real_receipts.json.
It also writes `chunk-input.json` next to OUT for xinfer/native/glimmer_real_chunk_probe.xsh,
which produces the XSH chunked-32 probe rows; compare prints the per-case probe
difference between the donor chunked rows and the XSH rows.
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
    inputs = {"probes": probes, "decode": 0, "cases": {}}
    for name in ("hi", "window", "tools"):
        ids = prompt_ids(tok, fixture, name)
        inputs["cases"][name] = {"tokens": len(ids), "ids": ids}
        chunk_row = chunked(ids)
        full_row = None
        if name != "tools":
            full = lm(mx.array([ids], dtype=mx.int32)).logits
            mx.eval(full)
            full_row = full[0, -1].astype(mx.float32).tolist()
        ref_row = receipts["cases"][name]["positions"][str(len(ids) - 1)]
        entry = {
            "tokens": len(ids),
            "ids_sha256": __import__("hashlib").sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest(),
            "chunked_probes": [round(chunk_row[p], 6) for p in probes],
            "chunked_vs_receipt": stats(chunk_row, ref_row),
        }
        if full_row is not None:
            entry["full_probes"] = [round(full_row[p], 6) for p in probes]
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
        print(name, json.dumps({k: v for k, v in entry.items() if k not in ("chunked_probes", "full_probes")}), flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result) + "\n")
    (out.parent / "chunk-input.json").write_text(json.dumps(inputs) + "\n")


def compare(donor_path: Path, xsh_path: Path) -> int:
    donor = json.loads(donor_path.read_text())
    xsh = json.loads(xsh_path.read_text())
    failures = 0
    for name, entry in donor["cases"].items():
        row = xsh["cases"].get(name)
        if row is None:
            print(f"MISSING {name}")
            failures += 1
            continue
        if row["tokens"] != entry["tokens"]:
            print(f"TOKENS {name} {row['tokens']} != {entry['tokens']}")
            failures += 1
            continue
        diffs = [abs(a - b) for a, b in zip(entry["chunked_probes"], row["probes"])]
        worst = max(diffs)
        nonzero = sum(1 for d in diffs if d > 0.0)
        print(f"{name}: donor chunked32 vs xsh chunked32 probe_max={worst:.6f} nonzero={nonzero}/{len(diffs)}")
        if name == "tools" and worst != 0.0:
            failures += 1
        if worst > 1.0:
            failures += 1
    print(f"chunk-compare: {failures} cases outside expectation")
    return 1 if failures else 0


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    if args[0] == "run" and len(args) in (2, 3, 4):
        model = Path(args[2]) if len(args) > 2 else ROOT / ".work/tmp/x6/model"
        meta = Path(args[3]) if len(args) > 3 else ROOT / ".work/tmp/x6/hf"
        run(Path(args[1]), model, meta)
        return 0
    if args[0] == "compare" and len(args) == 3:
        return compare(Path(args[1]), Path(args[2]))
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
