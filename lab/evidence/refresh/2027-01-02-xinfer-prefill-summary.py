#!/usr/bin/env python3
"""Summarize the matched workload arms (grade.json + run.json + turns.jsonl) into the JSON that
sits next to 2027-01-02-xinfer-prefill-path-m1max.md.

usage: summary.py OUT_JSON LABEL=DIR [LABEL=DIR ...]
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path


def summarize(root: Path) -> dict:
    out: dict = {"root": str(root)}
    grade = json.loads((root / "grade.json").read_text()) if (root / "grade.json").exists() else None
    run = json.loads((root / "run.json").read_text()) if (root / "run.json").exists() else None
    if run:
        out["label"] = run.get("label")
        out["elapsed_s"] = round(run.get("elapsed_s", 0), 1)
        out["budget_exhausted"] = run.get("budget_exhausted")
    if grade:
        out["accepted"] = grade.get("accepted")
        out["total"] = grade.get("total")
        out["accepted_per_hour"] = grade.get("accepted_per_hour")
        out["accepted_ids"] = [t["id"] for t in grade.get("tasks", []) if t.get("accepted")]
    if run:
        m = run["metrics"]
        out.update({
            "requests": m.get("requests"), "completed": m.get("completed_requests"),
            "aborted": m.get("aborted_requests"), "failed": m.get("failed_requests"),
            "prompt_tokens": m.get("prompt_tokens_total"),
            "completion_tokens": m.get("completion_tokens_total"),
            "cached_tokens": m.get("reported_cached_tokens_total"),
            "decode_tps": m.get("decode", {}).get("agg_decode_tps"),
            "effective_tps": m.get("effective", {}).get("tps"),
            "wall_tps": m.get("wall_tps"),
            "ttft_median_s": round(m.get("ttft_ms", {}).get("median", 0) / 1000, 1),
            "ttft_first_median_s": round(m.get("ttft_ms_first_turn", {}).get("median", 0) / 1000, 1),
            "ttft_continuation_median_s": round(m.get("ttft_ms_continuation", {}).get("median", 0) / 1000, 1),
            "peak_rss_mb": m.get("peak_rss_mb"),
            "tool_calls": m.get("tool_calls"),
            "reliability": run.get("reliability_events"),
        })
    turns = root / "turns.jsonl"
    if turns.exists():
        rows = [json.loads(l) for l in turns.read_text().splitlines() if l.strip()]
        rates = []
        for t in rows:
            if t.get("error") or t.get("ttft_ms") is None or t.get("completion_tokens", 0) < 2:
                continue
            d = (t["total_ms"] - t["ttft_ms"]) / 1000.0
            if d > 0.5:
                rates.append((t["completion_tokens"] - 1) / d)
        rates.sort()
        out["per_turn_decode_tps_median"] = round(statistics.median(rates), 2) if rates else None
        out["turns_logged"] = len(rows)
    peak = root / "server-peak.kb"
    if peak.exists():
        try:
            out["peak_file_mb"] = round(int(peak.read_text().split()[0]) / 1024)
        except (ValueError, IndexError):
            pass
    return out


def main() -> int:
    out_path = Path(sys.argv[1])
    result = {}
    for item in sys.argv[2:]:
        label, path = item.split("=", 1)
        result[label] = summarize(Path(path))
    out_path.write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
