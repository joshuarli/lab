#!/usr/bin/env python3
"""Summarizes the recorded raw probe outputs under xld-perf/results into the
small tables the research record cites.

Usage: python3 xld-perf/summarize.py

Reads results/raw-aarch64 and results/raw-x86 and writes
results/phases.tsv, results/profile-top.tsv, results/kernels.tsv and
results/copy.tsv. Raw files are the evidence; these tables are derivations.
"""
import collections
import glob
import json
import os
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"


def read_phase(path: pathlib.Path):
    rows = []
    for line in path.read_text().splitlines():
        parts = line.split("\t")
        if parts[0] != "PHASE":
            continue
        if len(parts) == 5:
            _, name, ns, rss_kb, hwm_kb = parts
            rows.append({"name": name, "ns": int(ns), "ticks": None, "rss_kb": int(rss_kb), "hwm_kb": int(hwm_kb)})
        else:
            _, name, ns, ticks, rss_kb, hwm_kb = parts
            rows.append({"name": name, "ns": int(ns), "ticks": int(ticks), "rss_kb": int(rss_kb), "hwm_kb": int(hwm_kb)})
    return rows


def phase_table(arch: str, label: str, path: pathlib.Path):
    rows = read_phase(path)
    if not rows or rows[0]["ticks"] is None:
        return []
    out = []
    prev = rows[0]
    startup_ticks = prev["ticks"]
    for row in rows[1:]:
        cpu_s = (row["ticks"] - prev["ticks"]) / 100.0
        wall_s = (row["ns"] - prev["ns"]) / 1e9
        out.append(
            {
                "arch": arch,
                "run": label,
                "phase": row["name"],
                "cpu_s": round(cpu_s, 2),
                "wall_s": round(wall_s, 2),
                "rss_mb": round(row["rss_kb"] * 1024 / 1e6, 1),
                "hwm_mb": round(row["hwm_kb"] * 1024 / 1e6, 1),
            }
        )
        prev = row
    out.append(
        {
            "arch": arch,
            "run": label,
            "phase": "startup",
            "cpu_s": round(startup_ticks / 100.0, 2),
            "wall_s": 0.0,
            "rss_mb": round(rows[0]["rss_kb"] * 1024 / 1e6, 1),
            "hwm_mb": round(rows[0]["hwm_kb"] * 1024 / 1e6, 1),
        }
    )
    return out


def write_phases():
    out = []
    a = RESULTS / "raw-aarch64"
    x = RESULTS / "raw-x86"
    for label, name in [
        ("aarch64 bind-mount objects", "phase-aarch64-bind.stderr"),
        ("aarch64 container-local objects", "phase-aarch64-local.stderr"),
        ("aarch64 first run", "phase-aarch64-inst.stderr"),
    ]:
        p = a / name
        if p.exists():
            out += phase_table("aarch64", label, p)
    for label, name in [
        ("x86_64 instrumented", "phase-x86-inst.stderr"),
        ("x86_64 runtime-stats run", "rs-x86.stderr"),
    ]:
        p = x / name
        if p.exists():
            out += phase_table("x86_64", label, p)
    write_tsv(RESULTS / "phases.tsv", ["arch", "run", "phase", "cpu_s", "wall_s", "rss_mb", "hwm_mb"], out)


def site_self_tables(path: pathlib.Path):
    d = json.loads(path.read_text())
    sites = d["sites"]
    edges = d["edges"]
    outgoing = collections.defaultdict(list)
    for e in edges:
        outgoing[e["caller"]].append(e)
    rows = []
    for i, s in enumerate(sites):
        sa = 0.0
        sb = 0.0
        sn = 0.0
        for e in outgoing[i]:
            c = sites[e["callee"]]
            share = min(1.0, e["calls"] / max(1, c["calls"]))
            sa += c["alloc_count"] * share
            sb += c["alloc_bytes"] * share
            sn += c["inclusive_ns"] * share
        rows.append(
            {
                "name": s["name"],
                "file": os.path.basename(s["file"]),
                "line": s["line"],
                "calls": s["calls"],
                "incl_s": round(s["inclusive_ns"] / 1e9, 2),
                "self_s": round(max(0.0, s["inclusive_ns"] - sn) / 1e9, 2),
                "self_allocs": int(max(0, s["alloc_count"] - sa)),
                "self_mb": round(max(0.0, s["alloc_bytes"] - sb) / 1e6, 1),
            }
        )
    # Collapse identical rows (one definition called from several sites reports the
    # same totals per site); keep the widest row per (name, file, line) and list
    # the call sites separately only in the raw profile.
    unique = {}
    for r in rows:
        key = (r["name"], r["file"], r["line"])
        if key not in unique or r["self_mb"] > unique[key]["self_mb"]:
            unique[key] = r
    return list(unique.values())


def write_profile_top():
    p = RESULTS / "raw-aarch64" / "profile-full-aarch64.json"
    if not p.exists():
        return
    rows = site_self_tables(p)
    out = []
    for metric, key in [("self_mb", "self_mb"), ("self_s", "self_s")]:
        for r in sorted(rows, key=lambda r: -r[key])[:25]:
            out.append({"rank_by": metric, **r})
    write_tsv(RESULTS / "profile-top.tsv", ["rank_by", "name", "file", "line", "calls", "incl_s", "self_s", "self_allocs", "self_mb"], out)


def read_rust(path: pathlib.Path):
    for line in path.read_text().splitlines():
        parts = line.split("\t")
        if parts and parts[0] == "rust":
            kv = {}
            for pair in parts[2:]:
                k, _, v = pair.partition("=")
                kv[k] = int(v)
            return parts[1], kv
    return None, {}


def write_kernels():
    out = []
    for arch, base in [("aarch64", RESULTS / "raw-aarch64"), ("x86_64", RESULTS / "raw-x86")]:
        floor = {}
        fp = base / "kernel-floor.tsv"
        if fp.exists():
            for line in fp.read_text().splitlines():
                parts = line.split("\t")
                if len(parts) >= 7 and parts[0] == "floor":
                    floor[parts[1]] = {
                        "wall_ms": int(parts[3].split("=")[1]),
                        "user_ms": int(parts[4].split("=")[1]),
                        "rss_kb": int(parts[6].split("=")[1]),
                    }
        for name, rp in [
            ("symbols", "kernel-xsh-symbols.json"),
            ("relocs", "kernel-xsh-relocs.json"),
            ("emit_load", "kernel-xsh-emit-load.json"),
            ("emit_emit", "kernel-xsh-emit-emit.json"),
        ]:
            p = base / rp
            if not p.exists():
                continue
            d = json.loads(p.read_text())
            e = d["execution"]
            w = d["wall_time_ns"]["execution_exclusive"] / 1e9
            fl = floor.get(f"xsh-parse-{name}" if name in ("symbols", "relocs") else f"xsh-emit-{name.split('_')[1]}")
            out.append(
                {
                    "arch": arch,
                    "kernel": f"xsh_{name}",
                    "ns": int(w * 1e9),
                    "allocs": e["alloc_count"],
                    "bytes": e["alloc_bytes"],
                    "peak": e["peak_bytes"],
                    "floor_wall_ms": fl["wall_ms"] if fl else "",
                }
            )
        for rpath in sorted(glob.glob(str(base / "kernel-rust-*.tsv"))):
            mode, kv = read_rust(pathlib.Path(rpath))
            if mode and "ns" in kv:
                out.append(
                    {
                        "arch": arch,
                        "kernel": f"rust_{mode}",
                        "ns": kv["ns"],
                        "allocs": kv["allocs"],
                        "bytes": kv["bytes"],
                        "peak": kv["peak"],
                        "floor_wall_ms": floor.get(f"rust-{mode}", {}).get("wall_ms", ""),
                    }
                )
    # Keep the aarch64 entries for a kernel that has both arches, labelled.
    write_tsv(RESULTS / "kernels.tsv", ["arch", "kernel", "ns", "allocs", "bytes", "peak", "floor_wall_ms"], out)


def probe_exec(path: pathlib.Path):
    d = json.loads(path.read_text())
    e = d["execution"]
    return e["alloc_count"], e["alloc_bytes"], e["peak_bytes"]


def write_copy():
    base_dir = RESULTS / "raw-aarch64"
    out = []
    rules_base = base_dir / "rules-base.json"
    if rules_base.exists():
        b_a, b_b, _ = probe_exec(rules_base)
        for p in sorted(base_dir.glob("rules-*.json")):
            name = p.stem.split("rules-")[1]
            if name in ("base", "f_bytes_len", "f_bytes_byte"):
                continue
            a, by, _ = probe_exec(p)
            out.append(
                {
                    "probe": "copy_rules",
                    "case": name,
                    "per_call_allocs": round((a - b_a) / 2000.0, 2),
                    "per_call_bytes": round((by - b_b) / 2000.0, 1),
                }
            )
    for n in (130, 650, 1300):
        b = base_dir / f"scale-base-{n}.json"
        if not b.exists():
            continue
        ba, bb, _ = probe_exec(b)
        for mode in ("is_dead", "address", "section", "layout_simple"):
            p = base_dir / f"scale-{mode}-{n}.json"
            if not p.exists():
                continue
            a, by, _ = probe_exec(p)
            out.append(
                {
                    "probe": f"objects={n}",
                    "case": mode,
                    "per_call_allocs": round((a - ba) / 2000.0, 2),
                    "per_call_bytes": round((by - bb) / 2000.0, 1),
                }
            )
    for pre, label, cfgs in [
        ("mod", "modcopy-simple", ["130-40-200", "1309-40-200"]),
        ("modfull", "modcopy-full-enum", ["130-40-200", "1309-40-200"]),
    ]:
        for cfg in cfgs:
            b = base_dir / f"{pre}-base-{cfg}.json"
            if not b.exists():
                continue
            ba, bb, _ = probe_exec(b)
            for mode in ("is_dead", "address_of", "definition"):
                q = base_dir / f"{pre}-{mode}-{cfg}.json"
                if not q.exists():
                    continue
                a, by, _ = probe_exec(q)
                out.append(
                    {
                        "probe": label,
                        "case": f"{cfg}:{mode}",
                        "per_call_allocs": round((a - ba) / 2000.0, 2),
                        "per_call_bytes": round((by - bb) / 2000.0, 1),
                    }
                )
    patterns = [base_dir / f"parts-{m}-{n}.json" for m in ("append", "spread") for n in (1000, 2000, 4000)]
    for p in patterns:
        if p.exists():
            a, by, peak = probe_exec(p)
            out.append({"probe": "parts", "case": p.stem.split("parts-")[1], "per_call_allocs": a, "per_call_bytes": by})
    for p in sorted(base_dir.glob("copy2-*.json")):
        name = p.stem.split("copy2-")[1]
        a, by, _ = probe_exec(p)
        out.append({"probe": "copy2_total", "case": name, "per_call_allocs": a, "per_call_bytes": by})
    write_tsv(RESULTS / "copy.tsv", ["probe", "case", "per_call_allocs", "per_call_bytes"], out)


def write_tsv(path: pathlib.Path, fields, rows):
    with path.open("w") as f:
        f.write("\t".join(fields) + "\n")
        for row in rows:
            f.write("\t".join(str(row.get(k, "")) for k in fields) + "\n")


def main():
    write_phases()
    write_profile_top()
    write_kernels()
    write_copy()
    print("wrote phases.tsv profile-top.tsv kernels.tsv copy.tsv")


if __name__ == "__main__":
    main()
