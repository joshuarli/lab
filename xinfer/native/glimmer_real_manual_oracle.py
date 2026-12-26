#!/usr/bin/env python3
"""Oracle checks for the XINF-6 real-checkpoint manual session transcript."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 5 or sys.argv[1] != "check":
        print(__doc__)
        print("usage: glimmer_real_manual_oracle.py check ACTUAL RECEIPTS SEALED_RECEIPTS [ABS_TOL] [REL_TOL]")
        return 2
    actual_path = Path(sys.argv[2])
    receipts = json.loads(Path(sys.argv[3]).read_text())
    sealed_receipts = json.loads(Path(sys.argv[4]).read_text())
    abs_tol = float(sys.argv[5]) if len(sys.argv) > 5 else 2e-2
    rel_tol = float(sys.argv[6]) if len(sys.argv) > 6 else 2e-2
    records: dict[str, object] = {}
    for line in actual_path.read_text().splitlines():
        if not line.strip():
            continue
        name, _, raw = line.partition(" ")
        if name in records:
            raise SystemExit(f"duplicate record {name}")
        records[name] = json.loads(raw)
    problems: list[str] = []
    stats = {"points": 0, "max_abs": 0.0, "max_ratio": 0.0, "over": 0, "worst": None}

    def expect(cond: bool, message: str) -> None:
        if not cond:
            problems.append(message)

    def cmp_value(label: str, cand: float, ref: float) -> None:
        diff = abs(cand - ref)
        limit = max(abs_tol, rel_tol * abs(ref))
        stats["points"] += 1
        if diff > stats["max_abs"]:
            stats["max_abs"] = diff
        ratio = diff / limit if limit > 0 else 0.0
        if ratio > stats["max_ratio"]:
            stats["max_ratio"] = ratio
            stats["worst"] = [label, cand, ref, diff]
        if diff > limit:
            stats["over"] += 1
            expect(False, f"{label}: cand {cand} ref {ref} diff {diff} > {limit}")

    def compare_row(label: str, cand: dict, ref: dict, probes: dict) -> None:
        expect(cand["argmax"] == ref["argmax"], f"{label}: argmax {cand['argmax']} != {ref['argmax']}")
        cmp_value(label + ".argmax", float(cand["top"][0][1]), float(ref["top"][0][1]))
        cand_top = {int(i): v for i, v in cand["top"]}
        ref_top = {int(i): v for i, v in ref["top"]}
        common = sorted(set(cand_top) & set(ref_top))
        expect(len(common) >= 12, f"{label}: only {len(common)} common top ids")
        for i in common:
            cmp_value(f"{label}.top[{i}]", float(cand_top[i]), float(ref_top[i]))
        matched = 0
        for key, ref_value in probes.items():
            if key in cand["probes"]:
                matched += 1
                cmp_value(f"{label}.probe[{key}]", float(cand["probes"][key]), float(ref_value))
        expect(matched == len(probes), f"{label}: probes {matched} != {len(probes)}")

    hi = receipts["cases"]["hi"]
    window = receipts["cases"]["window"]
    tools = receipts["cases"]["tools"]

    long_case = records.get("long.result")
    expect(long_case is not None, "missing long.result")
    if long_case:
        expect(long_case["tokens"] == window["greedy_tokens"], f"long: tokens {long_case['tokens']} != {window['greedy_tokens']}")
        expect(long_case["reason"] == "max-tokens", f"long: reason {long_case['reason']}")
        expect(long_case["prompt_tokens"] == window["prompt_tokens"], f"long: prompt_tokens {long_case['prompt_tokens']}")
        last = long_case["last_logits"]
        expect(len(last["top"]) == 16 and len(last["probes"]) == len(receipts["probes"]), "long: last_logits shape")
        expect(last["margin"] > 0.0, "long: last_logits margin")

    mixed = records.get("mixed.result")
    expect(mixed is not None, "missing mixed.result")
    if mixed:
        expect(mixed["m1_tokens"] == hi["greedy_tokens"][:2], f"mixed: m1 tokens {mixed['m1_tokens']} != {hi['greedy_tokens'][:2]}")
        expect(mixed["m2_tokens"] == window["greedy_tokens"][:2], f"mixed: m2 tokens {mixed['m2_tokens']} != {window['greedy_tokens'][:2]}")
        expect(mixed["m1_finish"] == "length" and mixed["m2_finish"] == "length", f"mixed: finishes {mixed['m1_finish']} {mixed['m2_finish']}")
        expect(mixed["m1_prompt"] == hi["prompt_tokens"], f"mixed: m1_prompt {mixed['m1_prompt']}")
        expect(mixed["m2_prompt"] == window["prompt_tokens"], f"mixed: m2_prompt {mixed['m2_prompt']}")
        expect(mixed["m1_closed"] > 0 and mixed["m2_closed"] > 0, "mixed: a lane never closed")
        expect(mixed["m1_closed"] < mixed["m2_closed"], f"mixed: short lane closed at {mixed['m1_closed']} not before long {mixed['m2_closed']}")
        expect(mixed["m1_events"] >= 4, f"mixed: m1 events {mixed['m1_events']}")
        expect(mixed["m2_events"] >= 1, f"mixed: m2 events {mixed['m2_events']}")

    first = records.get("ssd.first")
    expect(first is not None, "missing ssd.first")
    if first:
        expect(first["tokens"] == tools["greedy_tokens"][:1], f"ssd.first: tokens {first['tokens']} != {tools['greedy_tokens'][:1]}")
        expect(first["finish"] == "length", f"ssd.first: finish {first['finish']}")
        expect(first["blocks"] == 1, f"ssd.first: blocks {first['blocks']}")
        expect(first["files"] == 1, f"ssd.first: files {first['files']}")
        expect(54_500_000 <= first["disk_bytes"] <= 54_600_000, f"ssd.first: disk_bytes {first['disk_bytes']}")

    second = records.get("ssd.second")
    expect(second is not None, "missing ssd.second")
    if second:
        expect(second["tokens"] == tools["greedy_tokens"][:2], f"ssd.second: tokens {second['tokens']} != {tools['greedy_tokens'][:2]}")
        expect(second["finish"] == "length", f"ssd.second: finish {second['finish']}")
        expect(second["matched"] == 512, f"ssd.second: matched {second['matched']}")
        expect(second["blocks"] == 1, f"ssd.second: blocks {second['blocks']}")
        expect(second["hits"] >= 1, f"ssd.second: hits {second['hits']}")
        expect(second["restored"] == 1, f"ssd.second: restored {second['restored']}")
        expect(second["recover_blocks"] == 1, f"ssd.second: recover_blocks {second['recover_blocks']}")
        expect(second["recover_hits"] == 0, f"ssd.second: recover_hits {second['recover_hits']}")
        expect(second["prompt_len"] == tools["prompt_tokens"], f"ssd.second: prompt_len {second.get('prompt_len')} != {tools['prompt_tokens']}")
        expect(second["prefill_tokens"] == tools["prompt_tokens"] - 512,
               f"ssd.second: prefill_tokens {second.get('prefill_tokens')} != {tools['prompt_tokens'] - 512}")

    followup = records.get("tools.followup")
    expect(followup is not None, "missing tools.followup")
    if followup:
        ref = receipts["cases"]["tools_followup"]
        expect(followup["prompt_len"] == ref["prompt_tokens"], f"tools.followup: prompt_len {followup['prompt_len']} != {ref['prompt_tokens']}")
        expect(followup["prompt_sha256"] == ref["prompt_sha256"], "tools.followup: prompt_sha256 mismatch")
        eos = (200001, 200008)
        ref_tokens = list(ref["greedy_tokens"])
        first_eos = next((i for i, t in enumerate(ref_tokens) if t in eos), len(ref_tokens))
        ref_tokens = ref_tokens[:first_eos]
        cand_tokens = followup["tokens"]
        steps = ref.get("greedy_steps") or []
        divergence = None
        for i in range(min(len(ref_tokens), len(cand_tokens))):
            if cand_tokens[i] == ref_tokens[i]:
                continue
            margin = steps[i]["margin"] if i < len(steps) else None
            top1 = steps[i]["top"][0][1] if i < len(steps) else 0.0
            tol = max(abs_tol, rel_tol * abs(top1))
            if margin is not None and margin <= 2.0 * tol and any(cand_tokens[i] == pair[0] for pair in steps[i]["top"][:2]):
                divergence = i
                break
            expect(False, f"tools.followup: token {i} {cand_tokens[i]} != {ref_tokens[i]} (margin {margin})")
            break
        if divergence is not None:
            print(f"tools.followup: allowed near-tie divergence at step {divergence} "
                  f"(ref margin {steps[divergence]['margin']} <= 2*tolerance; ref top2 "
                  f"{[p[0] for p in steps[divergence]['top'][:2]]}, candidate {cand_tokens[divergence]})")
        expect(len(cand_tokens) == len(ref_tokens),
               f"tools.followup: length {len(cand_tokens)} != {len(ref_tokens)}")
        expected_finish = "stop" if first_eos < len(ref["greedy_tokens"]) else "length"
        expect(followup["finish"] == expected_finish, f"tools.followup: finish {followup['finish']} != {expected_finish}")
        expect(len(followup["tokens"]) > 0, "tools.followup: empty completion")
        expect(followup["closed"] is True, "tools.followup: not closed")

    for name, ref_case in sealed_receipts["cases"].items():
        prompt = records.get(f"sealed.prompt.{name}")
        expect(prompt is not None, f"missing sealed.prompt.{name}")
        if prompt:
            expect(prompt["tokens"] == ref_case["prompt_tokens"], f"sealed.prompt.{name}: tokens {prompt['tokens']} != {ref_case['prompt_tokens']}")
            expect(prompt["sha256"] == ref_case["prompt_sha256"], f"sealed.prompt.{name}: sha256 mismatch")
            expect(prompt["full"] == ref_case["full_tokens"], f"sealed.prompt.{name}: full {prompt['full']}")
        rows = records.get(f"sealed.logits.{name}")
        expect(rows is not None, f"missing sealed.logits.{name}")
        if rows:
            for pos, ref_row in ref_case["positions"].items():
                cand_row = rows.get(pos)
                expect(cand_row is not None, f"sealed.logits.{name}: missing pos {pos}")
                if cand_row:
                    compare_row(f"sealed.logits.{name}[{pos}]", cand_row, ref_row, ref_row["probes"])
        if ref_case.get("greedy_tokens"):
            greedy = records.get(f"sealed.greedy.{name}")
            expect(greedy is not None, f"missing sealed.greedy.{name}")
            if greedy:
                expect(greedy["tokens"] == ref_case["greedy_tokens"], f"sealed.greedy.{name}: tokens {greedy['tokens']} != {ref_case['greedy_tokens']}")
                expect(greedy["reason"] == "max-tokens", f"sealed.greedy.{name}: reason {greedy['reason']}")

    for p in problems:
        print("FAIL", p)
    print(f"real-manual: {len(problems)} failures; points={stats['points']} max_abs={stats['max_abs']:.5f} max_ratio={stats['max_ratio']:.3f} over={stats['over']} worst={stats['worst']}")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
