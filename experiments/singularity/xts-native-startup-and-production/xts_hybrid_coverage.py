#!/usr/bin/env python3
"""Compare default vs hybrid native admission on xts@2a38f87 profiles.

Cross-checks default-mode exclusive-time totals against `native-lex coverage --json`
(`xsh-native-coverage/1`) and computes hybrid-mode profile-weighted admission,
newly unlocked hybrid functions, top uncovered hotspots, and greedy blocker
unlock ladders.

IMPORTANT: `xsht profile --json` reports ordinary interpreter elapsed exclusive
time, NOT native CPU time (pending XSH-738 unified profiler). Every receipt
explicitly carries this caveat.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Any


NATIVE_RE = re.compile(r'Native\s*\{\s*index:\s*(\d+),\s*name:\s*"([^"]+)",.*?boundaries:\s*&\[([^\]]*)\]')


def split_top_level_commas(text: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if in_str:
            buf.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
            buf.append(ch)
        elif ch in "([{":
            depth += 1
            buf.append(ch)
        elif ch in ")]}":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch == "," and depth == 0:
            part = "".join(buf).strip()
            if part:
                parts.append(part)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def canonicalize_construct(raw: str) -> str:
    """Group structurally identical refusal classes cleanly while keeping raw detail."""
    if raw.startswith("a check that ") and " is Other(" in raw:
        return "is-check against ValidatedType"
    if raw.startswith("Error(") and " as Record(" in raw:
        return "Error-as-Record payload coercion"
    if raw.startswith("the captured variable "):
        return "captured variable"
    if raw.startswith("a call to "):
        return "call to refused function"
    return raw


def parse_package(compiled_rs: Path, stdout_log: Path) -> tuple[dict[str, dict[str, Any]], dict[str, list[str]]]:
    compiled: dict[str, dict[str, Any]] = {}
    text = compiled_rs.read_text(encoding="utf-8")
    for m in NATIVE_RE.finditer(text):
        idx = int(m.group(1))
        name = m.group(2)
        b_str = m.group(3).strip()
        boundaries = len(split_top_level_commas(b_str)) if b_str else 0
        compiled[name] = {"index": idx, "boundaries": boundaries}

    refused: dict[str, list[str]] = {}
    for line in stdout_log.read_text(encoding="utf-8").splitlines():
        if not line.startswith("interpreted: "):
            continue
        body = line[len("interpreted: "):]
        # Split on first ": " after function name
        sep = body.find(": ")
        if sep == -1:
            continue
        name = body[:sep]
        reasons = split_top_level_commas(body[sep + 2:])
        refused[name] = reasons
    return compiled, refused


def load_profile_by_fn(profile_path: Path, known_names: set[str]) -> tuple[dict[str, dict[str, int]], int, int, int]:
    doc = json.loads(profile_path.read_text(encoding="utf-8"))
    by_fn: dict[str, dict[str, int]] = defaultdict(lambda: {"exclusive_ns": 0, "calls": 0})
    total_ns = 0
    unmatched_sites = 0
    unmatched_ns = 0

    # Index known names by (realpath(file), short_name) and suffix for conservative fallback
    by_pair: dict[tuple[str, str], list[str]] = defaultdict(list)
    for k in known_names:
        dot = k.rfind(".")
        if dot > 0:
            by_pair[(k[:dot], k[dot + 1:])].append(k)

    for site in doc.get("sites", []):
        kind = site.get("kind")
        if kind not in ("pure", "proc"):
            continue
        excl = max(0, int(site.get("exclusive_ns", 0)))
        calls = max(0, int(site.get("calls", 0)))
        total_ns += excl
        name = site.get("name", "")
        dspan = site.get("definition_span") or {}
        sfile = dspan.get("file", "")
        cfile = os.path.realpath(sfile) if sfile and not sfile.startswith("<") else sfile

        matched: str | None = None
        cand = f"{cfile}.{name}"
        if cand in known_names:
            matched = cand
        elif (cfile, name) in by_pair and len(by_pair[(cfile, name)]) == 1:
            matched = by_pair[(cfile, name)][0]
        elif name in known_names:
            matched = name

        if matched is not None:
            by_fn[matched]["exclusive_ns"] += excl
            by_fn[matched]["calls"] += calls
        else:
            unmatched_sites += 1
            unmatched_ns += excl

    return dict(by_fn), total_ns, unmatched_sites, unmatched_ns


def greedy_ladder(
    refused_map: dict[str, list[str]],
    excl_by_fn: dict[str, dict[str, int]],
    normalize: bool,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    fn_blockers: dict[str, list[str]] = {}
    for fn, raw_list in refused_map.items():
        if normalize:
            seen: list[str] = []
            for r in raw_list:
                c = canonicalize_construct(r)
                if c not in seen:
                    seen.append(c)
            fn_blockers[fn] = seen
        else:
            fn_blockers[fn] = list(raw_list)

    # Weights: sum of exclusive_ns of all refused functions containing construct
    weight_ns: dict[str, int] = defaultdict(int)
    weight_cnt: dict[str, int] = defaultdict(int)
    for fn, constructs in fn_blockers.items():
        ns = excl_by_fn.get(fn, {}).get("exclusive_ns", 0)
        for c in constructs:
            weight_ns[c] += ns
            weight_cnt[c] += 1
    weights = [
        {"construct": c, "exclusive_ns": weight_ns[c], "functions": weight_cnt[c]}
        for c in sorted(weight_ns.keys(), key=lambda x: (-weight_ns[x], x))
    ]

    # Greedy single-blocker unlock ladder (exact match to native-lex coverage)
    remaining = set(fn_blockers.keys())
    admitted: set[str] = set()
    steps: list[dict[str, Any]] = []
    cum_ns = 0
    while True:
        cand_ns: dict[str, int] = defaultdict(int)
        cand_cnt: dict[str, int] = defaultdict(int)
        for fn in remaining:
            pending = [c for c in fn_blockers[fn] if c not in admitted]
            if len(pending) == 1:
                c = pending[0]
                cand_ns[c] += excl_by_fn.get(fn, {}).get("exclusive_ns", 0)
                cand_cnt[c] += 1
        if not cand_ns:
            break
        best = max(cand_ns.keys(), key=lambda c: (cand_ns[c], cand_cnt[c], c))
        ns = cand_ns[best]
        cnt = cand_cnt[best]
        cum_ns += ns
        admitted.add(best)
        remaining = {fn for fn in remaining if any(c not in admitted for c in fn_blockers[fn])}
        steps.append({
            "construct": best,
            "unlocked_exclusive_ns": ns,
            "unlocked_functions": cnt,
            "cumulative_unlocked_ns": cum_ns,
        })
    return weights, steps


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--default-pkg", type=Path, required=True)
    ap.add_argument("--default-log", type=Path, required=True)
    ap.add_argument("--hybrid-pkg", type=Path, required=True)
    ap.add_argument("--hybrid-log", type=Path, required=True)
    ap.add_argument("--profiles-dir", type=Path, required=True)
    ap.add_argument("--native-lex-cov-dir", type=Path, required=True)
    ap.add_argument("--workloads", default="stuff-check-clean,voxl-bundle-client,stuff-dashboard-transpile")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    def_comp, def_ref = parse_package(args.default_pkg / "compiled.rs", args.default_log)
    hyb_comp, hyb_ref = parse_package(args.hybrid_pkg / "compiled.rs", args.hybrid_log)
    known = set(def_comp) | set(def_ref) | set(hyb_comp) | set(hyb_ref)

    report: dict[str, Any] = {
        "tool": "xts-hybrid-coverage",
        "basis_caveat": "ordinary_interpreter_elapsed_exclusive_ns_from_xsht_profile_NOT_native_cpu_coverage",
        "function_counts": {
            "total_known": len(known),
            "default_compiled": len(def_comp),
            "default_refused": len(def_ref),
            "hybrid_compiled": len(hyb_comp),
            "hybrid_refused": len(hyb_ref),
            "hybrid_newly_compiled": len(set(hyb_comp) - set(def_comp)),
        },
        "workloads": {},
    }

    for w in [x.strip() for x in args.workloads.split(",") if x.strip()]:
        prof_path = args.profiles_dir / f"{w}.profile.json"
        official_path = args.native_lex_cov_dir / f"native-lex-default-{w}.json"
        official = json.loads(official_path.read_text(encoding="utf-8"))

        by_fn, total_ns, unmatched_sites, unmatched_ns = load_profile_by_fn(prof_path, known)
        def_cov_ns = sum(by_fn.get(fn, {}).get("exclusive_ns", 0) for fn in def_comp)
        hyb_cov_ns = sum(by_fn.get(fn, {}).get("exclusive_ns", 0) for fn in hyb_comp)
        delta_fns = sorted(
            set(hyb_comp) - set(def_comp),
            key=lambda fn: -by_fn.get(fn, {}).get("exclusive_ns", 0),
        )
        delta_ns = sum(by_fn.get(fn, {}).get("exclusive_ns", 0) for fn in delta_fns)

        hyb_weights_raw, hyb_steps_raw = greedy_ladder(hyb_ref, by_fn, normalize=False)
        hyb_weights_grp, hyb_steps_grp = greedy_ladder(hyb_ref, by_fn, normalize=True)

        hotspots = sorted(
            [fn for fn in hyb_ref if by_fn.get(fn, {}).get("exclusive_ns", 0) > 0],
            key=lambda fn: -by_fn[fn]["exclusive_ns"],
        )[:25]

        off_cov_ns = official["exclusive"]["covered_ns"]
        off_tot_ns = official["exclusive"]["total_ns"]
        discrepancy_pct = abs(def_cov_ns - off_cov_ns) / max(1, off_tot_ns) * 100.0

        w_entry = {
            "official_native_lex_default": {
                "functions_covered": official["functions"]["covered"],
                "functions_total": official["functions"]["total"],
                "exclusive_total_ns": off_tot_ns,
                "exclusive_covered_ns": off_cov_ns,
                "exclusive_ratio": official["exclusive"]["ratio"],
                "unmatched_sites": official["unmatched"]["sites"],
                "unmatched_exclusive_ns": official["unmatched"]["exclusive_ns"],
            },
            "join_cross_check": {
                "python_default_covered_ns": def_cov_ns,
                "official_default_covered_ns": off_cov_ns,
                "discrepancy_pct_of_total": round(discrepancy_pct, 4),
                "python_unmatched_sites": unmatched_sites,
                "python_unmatched_ns": unmatched_ns,
            },
            "default_exclusive_ratio": round(def_cov_ns / max(1, total_ns), 6),
            "hybrid_exclusive_covered_ns": hyb_cov_ns,
            "hybrid_exclusive_ratio": round(hyb_cov_ns / max(1, total_ns), 6),
            "hybrid_delta_exclusive_ns": delta_ns,
            "hybrid_delta_pct_points": round((hyb_cov_ns - def_cov_ns) / max(1, total_ns) * 100.0, 2),
            "hybrid_top_unlocked_functions": [
                {
                    "name": fn,
                    "exclusive_ns": by_fn.get(fn, {}).get("exclusive_ns", 0),
                    "share_pct": round(by_fn.get(fn, {}).get("exclusive_ns", 0) / max(1, total_ns) * 100.0, 2),
                    "calls": by_fn.get(fn, {}).get("calls", 0),
                    "boundaries": hyb_comp[fn]["boundaries"],
                }
                for fn in delta_fns[:15]
                if by_fn.get(fn, {}).get("exclusive_ns", 0) > 0
            ],
            "hybrid_top_uncovered_hotspots": [
                {
                    "name": fn,
                    "exclusive_ns": by_fn[fn]["exclusive_ns"],
                    "share_pct": round(by_fn[fn]["exclusive_ns"] / max(1, total_ns) * 100.0, 2),
                    "calls": by_fn[fn]["calls"],
                    "blockers": hyb_ref[fn],
                }
                for fn in hotspots
            ],
            "hybrid_blocker_weights_grouped": [
                {
                    **row,
                    "share_pct": round(row["exclusive_ns"] / max(1, total_ns) * 100.0, 2),
                }
                for row in hyb_weights_grp[:20]
            ],
            "hybrid_greedy_unlock_ladder_grouped": [
                {
                    **row,
                    "unlocked_pct": round(row["unlocked_exclusive_ns"] / max(1, total_ns) * 100.0, 2),
                    "projected_hybrid_pct": round((hyb_cov_ns + row["cumulative_unlocked_ns"]) / max(1, total_ns) * 100.0, 2),
                }
                for row in hyb_steps_grp[:15]
            ],
            "hybrid_greedy_unlock_ladder_raw_top15": [
                {
                    **row,
                    "unlocked_pct": round(row["unlocked_exclusive_ns"] / max(1, total_ns) * 100.0, 2),
                    "projected_hybrid_pct": round((hyb_cov_ns + row["cumulative_unlocked_ns"]) / max(1, total_ns) * 100.0, 2),
                }
                for row in hyb_steps_raw[:15]
            ],
        }
        report["workloads"][w] = w_entry
        print(
            f"cov {w:26s}: default={w_entry['official_native_lex_default']['exclusive_ratio']*100:5.2f}% "
            f"(py={w_entry['default_exclusive_ratio']*100:5.2f}%, diff={discrepancy_pct:.3f}%) -> "
            f"hybrid={w_entry['hybrid_exclusive_ratio']*100:5.2f}% (+{w_entry['hybrid_delta_pct_points']:.2f}pp)"
        )
        for st in w_entry["hybrid_greedy_unlock_ladder_grouped"][:6]:
            print(
                f"    unlock {st['construct']:34s}: +{st['unlocked_pct']:5.2f}pp "
                f"({st['unlocked_functions']:3d} fns) -> {st['projected_hybrid_pct']:5.2f}%"
            )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
