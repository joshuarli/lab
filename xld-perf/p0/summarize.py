#!/usr/bin/env python3
"""Derives the summary tables for the LAB-10 P0 prototype measurements from
xld-perf/p0/results raw files.

Usage: python3 xld-perf/p0/summarize.py
Writes plain.tsv, phases.tsv, rs.tsv and rows.tsv next to the raw results.
"""
import glob
import json
import os
import pathlib
import statistics

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / "results"


def parse_kv(parts):
    out = {}
    for p in parts:
        if "=" in p:
            k, _, v = p.partition("=")
            out[k] = v
    return out


def read_plain():
    rows = []
    for p in sorted(RES.glob("plain-*.floor")):
        stem = p.stem
        _, variant, rnd = stem.split("-")
        for line in p.read_text().splitlines():
            parts = line.split("\t")
            if parts and parts[0] == "floor":
                kv = parse_kv(parts[3:])
                rows.append(
                    {
                        "variant": variant,
                        "round": rnd,
                        "wall_ms": int(kv.get("wall_ms", 0)),
                        "user_ms": int(kv.get("user_ms", 0)),
                        "system_ms": int(kv.get("system_ms", 0)),
                        "max_rss_bytes": int(kv.get("max_rss_bytes", 0)),
                    }
                )
    return rows


def write_plain(rows):
    with (RES / "plain.tsv").open("w") as f:
        f.write("variant\tround\twall_ms\tuser_ms\tsystem_ms\tmax_rss_bytes\n")
        for r in rows:
            f.write(f"{r['variant']}\t{r['round']}\t{r['wall_ms']}\t{r['user_ms']}\t{r['system_ms']}\t{r['max_rss_bytes']}\n")
    variants = {}
    for r in rows:
        variants.setdefault(r["variant"], []).append(r)
    with (RES / "plain-summary.tsv").open("w") as f:
        f.write("variant\truns\twall_ms_median\twall_ms_min\twall_ms_max\tuser_ms_median\tmax_rss_mb_median\n")
        for v, rs in sorted(variants.items()):
            walls = [r["wall_ms"] for r in rs]
            users = [r["user_ms"] for r in rs]
            rss = [r["max_rss_bytes"] for r in rs]
            f.write(
                f"{v}\t{len(rs)}\t{statistics.median(walls):.0f}\t{min(walls)}\t{max(walls)}\t{statistics.median(users):.0f}\t{statistics.median(rss) / 1e6:.1f}\n"
            )


def read_phase(path):
    rows = []
    for line in path.read_text().splitlines():
        parts = line.split("\t")
        if parts and parts[0] == "PHASE" and len(parts) == 6:
            rows.append(
                {
                    "name": parts[1],
                    "ns": int(parts[2]),
                    "ticks": int(parts[3]),
                    "rss_kb": int(parts[4]),
                    "hwm_kb": int(parts[5]),
                }
            )
    return rows


def write_phases():
    out = []
    for p in sorted(RES.glob("inst-*-*.stderr")):
        _, variant, rnd = p.stem.split("-")
        rows = read_phase(p)
        if not rows:
            continue
        prev = rows[0]
        out.append(
            {
                "variant": variant,
                "round": rnd,
                "phase": "startup",
                "cpu_s": round(prev["ticks"] / 100.0, 2),
                "wall_s": 0.0,
                "rss_mb": round(prev["rss_kb"] * 1024 / 1e6, 1),
                "hwm_mb": round(prev["hwm_kb"] * 1024 / 1e6, 1),
            }
        )
        for row in rows[1:]:
            out.append(
                {
                    "variant": variant,
                    "round": rnd,
                    "phase": row["name"],
                    "cpu_s": round((row["ticks"] - prev["ticks"]) / 100.0, 2),
                    "wall_s": round((row["ns"] - prev["ns"]) / 1e9, 2),
                    "rss_mb": round(row["rss_kb"] * 1024 / 1e6, 1),
                    "hwm_mb": round(row["hwm_kb"] * 1024 / 1e6, 1),
                }
            )
            prev = row
    with (RES / "phases.tsv").open("w") as f:
        f.write("variant\tround\tphase\tcpu_s\twall_s\trss_mb\thwm_mb\n")
        for r in out:
            f.write(f"{r['variant']}\t{r['round']}\t{r['phase']}\t{r['cpu_s']}\t{r['wall_s']}\t{r['rss_mb']}\t{r['hwm_mb']}\n")
    # Per-run totals.
    with (RES / "phase-totals.tsv").open("w") as f:
        f.write("variant\tround\tprep_cpu_s\tlink_cpu_s\ttotal_cpu_s\tfinal_hwm_mb\n")
        for p in sorted(RES.glob("inst-*-*.stderr")):
            _, variant, rnd = p.stem.split("-")
            rows = read_phase(p)
            if not rows:
                continue
            prep = rows[0]["ticks"] / 100.0
            total = rows[-1]["ticks"] / 100.0
            f.write(f"{variant}\t{rnd}\t{prep:.2f}\t{total - prep:.2f}\t{total:.2f}\t{rows[-1]['hwm_kb'] * 1024 / 1e6:.1f}\n")


def write_rs():
    with (RES / "rs.tsv").open("w") as f:
        f.write(
            "variant\tround\tprep_allocs\tprep_bytes\tprep_peak\texec_allocs\texec_bytes\texec_peak\texec_wall_s\texec_cpu_s\n"
        )
        for p in sorted(RES.glob("rs-*-*.json")):
            _, variant, rnd = p.stem.split("-")
            try:
                d = json.loads(p.read_text())
            except Exception:
                continue
            c = d["construction"]
            e = d["execution"]
            w = d["wall_time_ns"]["execution_exclusive"] / 1e9
            cpu = d["cpu_time_ns"]["execution_exclusive"] / 1e9
            f.write(
                f"{variant}\t{rnd}\t{c['alloc_count']}\t{c['alloc_bytes']}\t{c['peak_bytes']}\t{e['alloc_count']}\t{e['alloc_bytes']}\t{e['peak_bytes']}\t{w:.2f}\t{cpu:.2f}\n"
            )


def write_rows():
    rows = []
    for p in sorted(RES.glob("row-*-*.json")):
        parts = p.stem.split("-")
        if len(parts) != 5:
            continue
        _, variant, mode, n, sec = parts
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        if d.get("status") != 0:
            continue
        e = d["execution"]
        rows.append((variant, mode, n, sec, e["alloc_count"], e["alloc_bytes"], e["peak_bytes"]))
    base = {}
    for v, mode, n, sec, ac, ab, pk in rows:
        if mode == "base":
            base[(v, n, sec)] = (ac, ab)
    with (RES / "rows.tsv").open("w") as f:
        f.write("variant\tmode\tobjects\tsections\tper_call_allocs\tper_call_bytes\n")
        for v, mode, n, sec, ac, ab, pk in rows:
            if mode == "base" or (v, n, sec) not in base:
                continue
            ba, bb = base[(v, n, sec)]
            f.write(f"{v}\t{mode}\t{n}\t{sec}\t{(ac - ba) / 2000:.2f}\t{(ab - bb) / 2000:.1f}\n")


def main():
    write_plain(read_plain())
    write_phases()
    write_rs()
    write_rows()
    print("wrote plain.tsv plain-summary.tsv phases.tsv phase-totals.tsv rs.tsv rows.tsv")


if __name__ == "__main__":
    main()
