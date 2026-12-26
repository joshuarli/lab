#!/usr/bin/env python3
"""Oracle checks for the XINF-6 real-checkpoint short session transcript.

Compares the candidate transcript emitted by xinfer/native/real_short.xsh to
the pinned oMLX reference receipts (xinfer/native/glimmer_real_receipts.json).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def close_tol(cand: float, ref: float, abs_tol: float, rel_tol: float) -> tuple[bool, float]:
    diff = abs(cand - ref)
    limit = max(abs_tol, rel_tol * abs(ref))
    return diff <= limit, diff


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    actual_path = Path(sys.argv[1])
    receipts_path = Path(sys.argv[2])
    abs_tol = float(sys.argv[3]) if len(sys.argv) > 3 else 2e-2
    rel_tol = float(sys.argv[4]) if len(sys.argv) > 4 else 2e-2
    receipts = json.loads(receipts_path.read_text())
    records: dict[str, object] = {}
    for line in actual_path.read_text().splitlines():
        if not line.strip():
            continue
        name, _, raw = line.partition(" ")
        if name in records:
            raise SystemExit(f"duplicate record {name}")
        records[name] = json.loads(raw)
    problems: list[str] = []
    stats = {"max_abs": 0.0, "max_ratio": 0.0, "points": 0, "over": 0, "worst": None}

    def expect(cond: bool, message: str) -> None:
        if not cond:
            problems.append(message)

    def cmp_value(label: str, cand: float, ref: float, tol_abs: float, tol_rel: float) -> None:
        ok, diff = close_tol(cand, ref, tol_abs, tol_rel)
        limit = max(tol_abs, tol_rel * abs(ref))
        stats["points"] += 1
        if diff > stats["max_abs"]:
            stats["max_abs"] = diff
        ratio = diff / limit if limit > 0 else 0.0
        if ratio > stats["max_ratio"]:
            stats["max_ratio"] = ratio
            stats["worst"] = [label, cand, ref, diff]
        if not ok:
            stats["over"] += 1
        expect(ok, f"{label}: cand {cand} ref {ref} diff {diff} > {limit}")

    def compare_row(label: str, cand: dict, ref: dict, probes: dict, tol_abs: float, tol_rel: float) -> None:
        expect(cand["argmax"] == ref["argmax"], f"{label}: argmax {cand['argmax']} != {ref['argmax']}")
        cmp_value(label + ".argmax", float(cand["top"][0][1]), float(ref["top"][0][1]), tol_abs, tol_rel)
        cand_top = {int(i): v for i, v in cand["top"]}
        ref_top = {int(i): v for i, v in ref["top"]}
        common = sorted(set(cand_top) & set(ref_top))
        expect(len(common) >= 12, f"{label}: only {len(common)} common top ids")
        for i in common:
            cmp_value(f"{label}.top[{i}]", float(cand_top[i]), float(ref_top[i]), tol_abs, tol_rel)
        matched_probes = 0
        for key, ref_value in probes.items():
            if key in cand["probes"]:
                matched_probes += 1
                cmp_value(f"{label}.probe[{key}]", float(cand["probes"][key]), float(ref_value), tol_abs, tol_rel)
        expect(matched_probes == len(probes), f"{label}: probes {matched_probes} != {len(probes)}")

    for name, ref_case in receipts["cases"].items():
        prompt = records.get(f"prompt.{name}")
        expect(prompt is not None, f"missing prompt.{name}")
        if prompt:
            expect(prompt["tokens"] == ref_case["prompt_tokens"], f"prompt.{name}: tokens {prompt['tokens']} != {ref_case['prompt_tokens']}")
            expect(prompt["sha256"] == ref_case["prompt_sha256"], f"prompt.{name}: sha256 mismatch")
            expect(prompt["full"] == ref_case["full_tokens"], f"prompt.{name}: full {prompt['full']} != {ref_case['full_tokens']}")
        rows = records.get(f"logits.{name}")
        expect(rows is not None, f"missing logits.{name}")
        if rows:
            for pos, ref_row in ref_case["positions"].items():
                cand_row = rows.get(pos)
                expect(cand_row is not None, f"logits.{name}: missing pos {pos}")
                if cand_row:
                    compare_row(f"logits.{name}[{pos}]", cand_row, ref_row, ref_row["probes"], abs_tol, rel_tol)
        if ref_case.get("greedy_tokens"):
            if name == "tools":
                server = records.get("tools.server")
                expect(server is not None, "missing tools.server")
                if server:
                    ref_tokens = list(ref_case["greedy_tokens"])
                    while ref_tokens and ref_tokens[-1] in (200001, 200008):
                        ref_tokens.pop()
                    expect(server["tokens"] == ref_tokens, f"tools.server: tokens differ: {server['tokens']} != {ref_tokens}")
                    frames = server["frames"]
                    expect(any('"tool_calls"' in f for f in frames), "tools.server: no tool_calls frame")
                    expect(any('read_file' in f for f in frames), "tools.server: no read_file call")
                    expect(any('/work/a.txt' in f for f in frames), "tools.server: no /work/a.txt argument")
                    expect(frames[-1] == "data: [DONE]\n\n", "tools.server: missing [DONE]")
                    expect(server["finish"] == "tool_calls", f"tools.server: finish {server['finish']}")
                    expect(server["completion_tokens"] == len(ref_tokens), f"tools.server: completion_tokens {server['completion_tokens']} != {len(ref_tokens)}")
            else:
                greedy = records.get(f"greedy.{name}")
                expect(greedy is not None, f"missing greedy.{name}")
                if greedy:
                    ref_tokens = list(ref_case["greedy_tokens"])
                    cand_tokens = greedy["tokens"]
                    steps = ref_case.get("greedy_steps") or []
                    divergence = None
                    prefix = min(len(ref_tokens), len(cand_tokens))
                    for i in range(prefix):
                        if cand_tokens[i] == ref_tokens[i]:
                            continue
                        if i < len(steps) and steps[i]["margin"] <= 2.0 * max(abs_tol, rel_tol * abs(steps[i]["top"][0][1])) \
                                and any(cand_tokens[i] == pair[0] for pair in steps[i]["top"][:2]):
                            divergence = i
                            break
                        expect(False, f"greedy.{name}: token {i} {cand_tokens[i]} != {ref_tokens[i]} (margin {steps[i]['margin'] if i < len(steps) else None})")
                        break
                    else:
                        expect(len(cand_tokens) == len(ref_tokens), f"greedy.{name}: tokens {cand_tokens} != {ref_tokens}")
                    if divergence is not None:
                        expect(len(cand_tokens) == len(ref_tokens), f"greedy.{name}: length {len(cand_tokens)} != {len(ref_tokens)}")
                        print(f"greedy.{name}: allowed near-tie divergence at step {divergence} "
                              f"(ref margin {steps[divergence]['margin']} <= 2*tolerance; ref top2 "
                              f"{[p[0] for p in steps[divergence]['top'][:2]]}, candidate {cand_tokens[divergence]})")
                    expect(greedy["reason"] == "max-tokens", f"greedy.{name}: reason {greedy['reason']}")
                    last = greedy["last_logits"]
                    expect(len(last["top"]) == 16, f"greedy.{name}: last_logits top len")
                    expect(last["margin"] > 0.0, f"greedy.{name}: last_logits margin")
                    expect(len(last["probes"]) == 64, f"greedy.{name}: last_logits probes")

    warm = records.get("warm.equivalence")
    expect(warm is not None, "missing warm.equivalence")
    if warm:
        expect(warm["max_diff"] <= 0.5, f"warm: max_diff {warm['max_diff']}")
        expect(warm["cold_argmax"] == warm["warm_argmax"], f"warm: argmax cold {warm['cold_argmax']} warm {warm['warm_argmax']}")

    stream = records.get("stream.run")
    expect(stream is not None, "missing stream.run")
    if stream:
        ref_hi = receipts["cases"]["hi"]
        stream_tokens = ref_hi["greedy_tokens"][:8]
        expect(stream["tokens"] == stream_tokens, f"stream: tokens {stream['tokens']} != {stream_tokens}")
        expect(stream["finish"] == "length", f"stream: finish {stream['finish']}")
        expect(stream["prompt_len"] == ref_hi["prompt_tokens"], f"stream: prompt_len {stream['prompt_len']}")
        expect(stream["completion_tokens"] == 8, f"stream: completion_tokens {stream['completion_tokens']}")
        frames = stream["frames"]
        expect(frames[-1] == "data: [DONE]\n\n", "stream: missing [DONE]")
        expect(any('"role":"assistant"' in f for f in frames), "stream: missing role frame")
        expect(any('"reasoning_content"' in f for f in frames), "stream: missing reasoning delta")
        final = [f for f in frames if '"usage"' in f]
        expect(len(final) == 1, f"stream: usage frames {len(final)}")
        if final:
            chunk = json.loads(final[0][len("data: "):].strip())
            expect(chunk["choices"][0]["finish_reason"] == "length", "stream: final finish_reason")
            expect(chunk["choices"][0]["index"] == 0, "stream: index")
            usage = chunk["usage"]
            expect(usage["prompt_tokens"] == ref_hi["prompt_tokens"], f"stream: usage prompt_tokens {usage['prompt_tokens']}")
            expect(usage["completion_tokens"] == 8, f"stream: usage completion_tokens {usage['completion_tokens']}")
            expect(usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"], "stream: usage total")

    cancel_mid = records.get("cancel.mid")
    cancel_run = records.get("cancel.run")
    expect(cancel_mid is not None, "missing cancel.mid")
    expect(cancel_run is not None, "missing cancel.run")
    if cancel_mid and cancel_run:
        expect(cancel_mid["closed"] is False, "cancel.mid: already closed")
        expect(cancel_run["closed"] is True, "cancel.run: not closed")
        expect(cancel_run["finish"] == "aborted", f"cancel.run: finish {cancel_run['finish']}")
        expect(cancel_run["aborted"] == 1, f"cancel.run: aborted {cancel_run['aborted']}")
        expect(cancel_run["tokens"] < 8, f"cancel.run: tokens {cancel_run['tokens']}")
        frames = cancel_run["frames"]
        expect(any('"finish_reason":"aborted"' in f for f in frames), "cancel.run: missing aborted final frame")
        expect(frames[-1] == "data: [DONE]\n\n", "cancel.run: missing [DONE]")

    for p in problems:
        print("FAIL", p)
    print(f"real-short: {len(problems)} failures; points={stats['points']} max_abs={stats['max_abs']:.5f} max_ratio={stats['max_ratio']:.3f} over={stats['over']} worst={stats['worst']}")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
