#!/usr/bin/env python3
"""Summarize a native-boundary sweep raw TSV: medians per engine and count,
per-call slopes between counts, and the boundary counter's ns per crossing."""

import argparse
import statistics
import sys


def rows(path):
    with open(path) as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            yield dict(zip(header, line.rstrip("\n").split("\t")))


def median(values):
    return statistics.median(values) if values else float("nan")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("raw")
    parser.add_argument("--out")
    options = parser.parse_args()
    data = list(rows(options.raw))
    counts = sorted({int(row["count"]) for row in data})
    table = {}
    for engine in ("interpreted", "native"):
        for count in counts:
            subset = [row for row in data if row["engine"] == engine and int(row["count"]) == count]
            wall = median([float(row["wall_ms"]) for row in subset])
            user = median([float(row["user_ms"]) for row in subset])
            sys_ = median([float(row["sys_ms"]) for row in subset])
            calls = median([float(row["boundary_calls"]) for row in subset if row["boundary_calls"]])
            ns = median([float(row["boundary_ns"]) for row in subset if row["boundary_ns"]])
            ns_per_call = ns / calls if calls else float("nan")
            table[(engine, count)] = (wall, user, sys_, calls, ns, ns_per_call)
    lines = []
    lines.append("engine\tcount\twall_ms\tuser_ms\tsys_ms\tboundary_calls\tboundary_ns\tnative_boundary_ns_per_call")
    for engine in ("interpreted", "native"):
        for count in counts:
            wall, user, sys_, calls, ns, ns_per_call = table[(engine, count)]
            lines.append(f"{engine}\t{count}\t{wall:.2f}\t{user:.2f}\t{sys_:.2f}\t" +
                         (f"{calls:.0f}\t{ns:.0f}\t{ns_per_call:.2f}" if calls else "\t\t"))
    lines.append("")
    lines.append("slope\tcount_from\tcount_to\tns_per_call")
    for (low, high) in zip(counts, counts[1:]):
        for engine in ("interpreted", "native"):
            if high - low < 1000:
                continue
            wall_low, user_low, *_ = table[(engine, low)]
            wall_high, user_high, *_ = table[(engine, high)]
            lines.append(f"{engine}_wall\t{low}\t{high}\t{(wall_high - wall_low) * 1e6 / (high - low):.1f}")
            lines.append(f"{engine}_user\t{low}\t{high}\t{(user_high - user_low) * 1e6 / (high - low):.1f}")
    print("\n".join(lines))
    if options.out:
        with open(options.out, "w") as handle:
            handle.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
