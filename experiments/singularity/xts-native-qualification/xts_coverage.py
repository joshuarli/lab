#!/usr/bin/env python3
"""Profile-weighted native compilation coverage and blocker coalition analyzer for XTS.

Mirrors xld/evaluation/native/coverage.xsh while fixing three documented limitations
(lab/docs/roadmap.md):
  1. Bracket-aware splitting of `interpreted:` blocker lists so nested types such as
     `Record([("end", Int), ("start", Int)])` are never fractured on inner commas.
  2. Strict source/function site matching with explicit accounting of any unmatched
     profile sites (never silently dropped).
  3. Complete simultaneous blocker-set reporting plus bounded 1-construct and
     2-construct coalition unlock rankings (while explicitly flagging transitive
     callee blockers separately from direct own-body constructs).
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def normalize_module_path(path: str) -> str:
    idx = path.rfind("/src/")
    if idx >= 0:
        return path[idx + 1 :]
    return path


def split_top_level(text: str) -> list[str]:
    """Split a comma-separated blocker list without splitting inside (), [], {}, or quotes."""
    parts: list[str] = []
    cur: list[str] = []
    depth = 0
    in_str = False
    escape = False
    for ch in text:
        if in_str:
            cur.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
            cur.append(ch)
        elif ch in "([{":
            depth += 1
            cur.append(ch)
        elif ch in ")]}":
            depth = max(0, depth - 1)
            cur.append(ch)
        elif ch == "," and depth == 0:
            item = "".join(cur).strip()
            if item:
                parts.append(item)
            cur = []
        else:
            cur.append(ch)
    tail = "".join(cur).strip()
    if tail:
        parts.append(tail)
    merged: list[str] = []
    for item in parts:
        if item == "which is not covered" and merged and merged[-1].startswith("a call to "):
            merged[-1] = merged[-1] + ", which is not covered"
        else:
            merged.append(item)
    return merged


def simplify_blocker(tok: str) -> str:
    """Group concrete type-parameterized blocker labels into readable construct families
    while retaining exact distinction for callee refusals."""
    if tok.startswith("a call to "):
        return "callee_not_covered"
    if tok.startswith("type ") or tok.startswith("Record(") or tok.startswith("Optional(") or tok.startswith("List(") or tok.startswith("Map(") or tok.startswith("Other("):
        # Preserve the outer wrapper family if applicable
        if tok.startswith("Other(\"Validated("):
            return "type:Validated(Nominal)"
        m = re.match(r"([A-Za-z_]+)\(", tok)
        if m:
            return f"type:{m.group(1)}"
    return tok


def parse_package(compiled_rs: Path, package_stdout: Path) -> tuple[set[str], dict[str, list[str]], dict[str, list[str]]]:
    compiled_text = compiled_rs.read_text(encoding="utf-8")
    compiled_raw = re.findall(r'name: "([^"]+)"', compiled_text)
    compiled = {normalize_module_path(name) for name in compiled_raw}

    raw_blockers: dict[str, list[str]] = {}
    direct_blockers: dict[str, list[str]] = {}
    for line in package_stdout.read_text(encoding="utf-8").splitlines():
        if not line.startswith("interpreted: "):
            continue
        body = line[len("interpreted: ") :]
        sep = body.find(": ")
        if sep < 0:
            continue
        fn_name = normalize_module_path(body[:sep].strip())
        rest = body[sep + 2 :].strip()
        toks = split_top_level(rest)
        raw_blockers[fn_name] = toks
        direct_blockers[fn_name] = [t for t in toks if not t.startswith("a call to ")]
    return compiled, raw_blockers, direct_blockers


def analyze_profile(
    profile_path: Path,
    compiled: set[str],
    raw_blockers: dict[str, list[str]],
    direct_blockers: dict[str, list[str]],
    dispatched: set[str] | None = None,
) -> dict[str, Any]:
    prof = json.loads(profile_path.read_text(encoding="utf-8"))
    sites = prof.get("sites", [])

    exclusive: dict[str, int] = defaultdict(int)
    inclusive: dict[str, int] = defaultdict(int)
    calls: dict[str, int] = defaultdict(int)
    non_fn_ns = 0
    unmatched_sites: dict[str, int] = defaultdict(int)

    all_known = compiled | set(raw_blockers.keys())

    for s in sites:
        kind = s.get("kind", "")
        ex = int(s.get("exclusive_ns", 0))
        inc = int(s.get("inclusive_ns", 0))
        cnt = int(s.get("calls", 0))
        if kind not in ("pure", "proc"):
            non_fn_ns += ex
            continue
        full = normalize_module_path(s.get("file", "")) + "." + s.get("name", "")
        exclusive[full] += ex
        inclusive[full] += inc
        calls[full] += cnt
        if full not in all_known:
            unmatched_sites[full] += ex

    total_fn_ns = sum(exclusive.values())
    unmatched_ns = sum(unmatched_sites.values())
    comparable_ns = total_fn_ns - unmatched_ns
    compiled_ns = sum(ns for fn, ns in exclusive.items() if fn in compiled)
    dispatched_ns = (
        sum(ns for fn, ns in exclusive.items() if dispatched is not None and fn in dispatched)
        if dispatched is not None
        else None
    )

    hotspots = []
    for fn, ex in sorted(exclusive.items(), key=lambda kv: kv[1], reverse=True)[:30]:
        is_comp = fn in compiled
        status = "compiled" if is_comp else ("interpreted" if fn in raw_blockers else "unmatched")
        hotspots.append(
            {
                "function": fn,
                "exclusive_ns": ex,
                "exclusive_pct": round(100.0 * ex / comparable_ns, 2) if comparable_ns else 0.0,
                "inclusive_ns": inclusive[fn],
                "calls": calls[fn],
                "status": status,
                "dispatched": (fn in dispatched) if dispatched is not None else None,
                "blockers": raw_blockers.get(fn, []),
                "direct_blockers": direct_blockers.get(fn, []),
            }
        )

    # Parse callee dependencies cleanly for exact transitive fixpoint unlock simulation
    callee_deps: dict[str, set[str]] = {}
    direct_families: dict[str, set[str]] = {}
    for fn, raw in raw_blockers.items():
        deps: set[str] = set()
        dfams: set[str] = set()
        for tok in raw:
            if tok.startswith("a call to ") and tok.endswith(", which is not covered"):
                target = tok[len("a call to ") : -len(", which is not covered")].strip()
                deps.add(normalize_module_path(target))
            elif tok.startswith("a call to "):
                target = tok[len("a call to ") :].strip()
                deps.add(normalize_module_path(target))
            else:
                dfams.add(simplify_blocker(tok))
        callee_deps[fn] = deps
        direct_families[fn] = dfams

    def simulate_transitive_unlock(admitted_constructs: set[str]) -> tuple[int, int, list[str]]:
        covered = set(compiled)
        newly: list[str] = []
        changed = True
        while changed:
            changed = False
            for fn in raw_blockers:
                if fn in covered:
                    continue
                if direct_families[fn].issubset(admitted_constructs) and callee_deps[fn].issubset(covered):
                    covered.add(fn)
                    newly.append(fn)
                    changed = True
        unlocked_ns = sum(exclusive.get(fn, 0) for fn in newly)
        return unlocked_ns, len(newly), newly

    # Own-body blocker family weights across all interpreted profiled functions
    callee_only_ns = 0
    callee_only_fns: list[tuple[str, int]] = []
    family_weight_ns: Counter[str] = Counter()
    family_fn_count: Counter[str] = Counter()

    for fn, ex in exclusive.items():
        if fn in compiled or fn not in raw_blockers:
            continue
        raw = raw_blockers[fn]
        d = direct_blockers[fn]
        if not d and raw:
            callee_only_ns += ex
            callee_only_fns.append((fn, ex))
        for fam in direct_families[fn]:
            family_weight_ns[fam] += ex
            family_fn_count[fam] += 1

    # Single-construct transitive fixpoint unlock across ALL direct blocker families
    all_direct_fams = sorted({fam for fams in direct_families.values() for fam in fams})
    single_transitive: list[dict[str, Any]] = []
    for fam in all_direct_fams:
        u_ns, u_cnt, u_fns = simulate_transitive_unlock({fam})
        if u_ns > 0 or family_weight_ns[fam] > 0:
            single_transitive.append(
                {
                    "family": fam,
                    "direct_weighted_ns": family_weight_ns[fam],
                    "direct_weighted_pct": round(100.0 * family_weight_ns[fam] / comparable_ns, 2) if comparable_ns else 0.0,
                    "direct_fn_count": family_fn_count[fam],
                    "transitive_unlock_ns": u_ns,
                    "transitive_unlock_pct": round(100.0 * u_ns / comparable_ns, 2) if comparable_ns else 0.0,
                    "transitive_unlock_fns": u_cnt,
                    "top_unlocked_fns": sorted(u_fns, key=lambda f: exclusive.get(f, 0), reverse=True)[:5],
                }
            )
    single_transitive.sort(key=lambda r: (r["transitive_unlock_ns"], r["direct_weighted_ns"]), reverse=True)

    # Bounded 2-construct transitive coalitions over top 15 families
    top_fams = [r["family"] for r in single_transitive[:15]]
    solo_map = {r["family"]: r["transitive_unlock_ns"] for r in single_transitive}
    coalitions = []
    for i in range(len(top_fams)):
        for j in range(i + 1, len(top_fams)):
            a, b = top_fams[i], top_fams[j]
            u_ns, u_cnt, u_fns = simulate_transitive_unlock({a, b})
            synergy = u_ns - solo_map.get(a, 0) - solo_map.get(b, 0)
            if u_ns > 0:
                coalitions.append(
                    {
                        "pair": sorted([a, b]),
                        "transitive_unlock_ns": u_ns,
                        "transitive_unlock_pct": round(100.0 * u_ns / comparable_ns, 2) if comparable_ns else 0.0,
                        "synergy_ns": synergy,
                        "synergy_pct": round(100.0 * synergy / comparable_ns, 2) if comparable_ns else 0.0,
                        "functions": u_cnt,
                        "top_unlocked_fns": sorted(u_fns, key=lambda f: exclusive.get(f, 0), reverse=True)[:5],
                    }
                )
    coalitions.sort(key=lambda c: c["transitive_unlock_ns"], reverse=True)

    return {
        "profile_file": str(profile_path),
        "raw_functions": {
            "compiled": len(compiled),
            "interpreted": len(raw_blockers),
            "total": len(compiled) + len(raw_blockers),
            "compiled_pct": round(100.0 * len(compiled) / (len(compiled) + len(raw_blockers)), 2),
        },
        "exclusive_ns": {
            "total_fn_ns": total_fn_ns,
            "non_fn_ns": non_fn_ns,
            "unmatched_ns": unmatched_ns,
            "comparable_ns": comparable_ns,
            "compiled_ns": compiled_ns,
            "weighted_compiled_pct": round(100.0 * compiled_ns / comparable_ns, 2) if comparable_ns else 0.0,
            "dispatched_ns": dispatched_ns,
            "weighted_dispatched_pct": round(100.0 * dispatched_ns / comparable_ns, 2)
            if (dispatched_ns is not None and comparable_ns)
            else None,
            "callee_only_blocked_ns": callee_only_ns,
            "callee_only_blocked_pct": round(100.0 * callee_only_ns / comparable_ns, 2) if comparable_ns else 0.0,
        },
        "unmatched_sites": [
            {"function": fn, "exclusive_ns": ns}
            for fn, ns in sorted(unmatched_sites.items(), key=lambda kv: kv[1], reverse=True)[:20]
        ],
        "hotspots": hotspots,
        "blocker_families": single_transitive[:20],
        "top_2_coalitions": coalitions[:15],
        "callee_only_top": [
            {"function": fn, "exclusive_ns": ns, "blockers": raw_blockers[fn]}
            for fn, ns in sorted(callee_only_fns, key=lambda kv: kv[1], reverse=True)[:15]
        ],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--compiled-rs", type=Path, required=True)
    ap.add_argument("--package-stdout", type=Path, required=True)
    ap.add_argument("--profile", type=Path, required=True)
    ap.add_argument("--dispatch-log", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    compiled, raw_blockers, direct_blockers = parse_package(args.compiled_rs, args.package_stdout)
    dispatched: set[str] | None = None
    if args.dispatch_log is not None and args.dispatch_log.exists():
        dispatched = set()
        for line in args.dispatch_log.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("xsh-native-dispatch\t"):
                parts = line.split("\t")
                if len(parts) >= 3:
                    dispatched.add(normalize_module_path(parts[2].strip()))

    report = analyze_profile(args.profile, compiled, raw_blockers, direct_blockers, dispatched)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    ex = report["exclusive_ns"]
    rf = report["raw_functions"]
    print(
        f"xts-native-coverage: raw={rf['compiled']}/{rf['total']} ({rf['compiled_pct']}%), "
        f"weighted_compiled={ex['weighted_compiled_pct']}% "
        f"(unmatched={ex['unmatched_ns']}ns, callee_only={ex['callee_only_blocked_pct']}%)"
    )
    if ex["weighted_dispatched_pct"] is not None:
        print(f"  weighted_dispatched={ex['weighted_dispatched_pct']}% ({len(dispatched or set())} named functions observed)")


if __name__ == "__main__":
    main()
