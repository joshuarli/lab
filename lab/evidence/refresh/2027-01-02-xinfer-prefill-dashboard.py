#!/usr/bin/env python3
"""Summarize the instrumented concurrent-workload probe (TICK/SUBMIT/ACCEPT/HUB lines).

usage: dashboard.py OUTDIR
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

out = Path(sys.argv[1])
log = (out / "server.log").read_text(errors="replace").splitlines()
ticks = []
submits = []
accepts = []
hubs = []
defers = []
pat_tick = re.compile(r"^TICK ms=(\d+) fwd=(\d+) rows=(\d+) pf=(\d+) pfr=(\d+) dec=(\d+) run=(\d+) pfl=(\d+)")
for line in log:
    m = pat_tick.match(line)
    if m:
        ticks.append(tuple(int(x) for x in m.groups()))
        continue
    if line.startswith("SUBMIT "):
        d = dict(kv.split("=") for kv in line.split()[1:])
        submits.append((int(d["ms"]), int(d["prompt"]), int(d["matched"])))
    elif line.startswith("DEFER "):
        d = dict(kv.split("=") for kv in line.split()[1:])
        defers.append(int(d["prompt"]))
    elif line.startswith("ACCEPT "):
        accepts.append(int(line.split("=")[1]))
    elif line.startswith("HUB "):
        hubs.append(int(line.split("=")[1]))

run = {}
rj = out / "run.json"
if rj.exists():
    run = json.loads(rj.read_text())
metrics = run.get("metrics", {})
wall = run.get("elapsed_s", 0.0)
n = len(ticks)
tick_ms = sum(t[0] for t in ticks)
fwd_ms = sum(t[1] for t in ticks)
rows = sum(t[2] for t in ticks)
pfr = sum(t[4] for t in ticks)
dec = sum(t[5] for t in ticks)
tiles = sum((t[2] + 31) // 32 for t in ticks)

print(f"wall_s {wall:.0f} requests {run.get('requests', '?')} tokens {metrics.get('tokens', '?')} "
      f"errors {metrics.get('errors', '?')}")
print(f"ticks {n} tick_ms_sum {tick_ms} ({tick_ms / max(wall, 1) / 10:.1f}% of wall) "
      f"fwd_ms_sum {fwd_ms} ({fwd_ms / max(wall, 1) / 10:.1f}% of wall)")
print(f"rows {rows} (prefill {pfr} decode {dec}) rows/s {rows / max(wall, 1):.1f} "
      f"tiles {tiles} ms/row {fwd_ms / max(rows, 1):.2f} ms/tile {fwd_ms / max(tiles, 1):.0f}")
print(f"defers n {len(defers)} prompts {defers}")
print(f"submit n {len(submits)} sum_ms {sum(s[0] for s in submits)} mean_ms {sum(s[0] for s in submits) / max(len(submits), 1):.0f} "
      f"max_ms {max([s[0] for s in submits], default=0)}; matched {sum(s[2] for s in submits)} of prompt {sum(s[1] for s in submits)}")
print(f"accept n {len(accepts)} sum_ms {sum(accepts)} mean_ms {sum(accepts) / max(len(accepts), 1):.0f} max_ms {max(accepts, default=0)}")
print(f"hub_steps {len(hubs)} sum_ms {sum(hubs)} mean_ms {sum(hubs) / max(len(hubs), 1):.2f} (covers tick+framing)")
print("tick buckets (rows): bucket count mean_ms p50_ms mean_rows mean_pf_lanes mean_pfr mean_dec mean_tiles")
for name, lo, hi in (("decode_only<=4", 0, 4), ("5..32", 5, 32), ("33..64", 33, 64), ("65..128", 65, 128),
                     ("129..256", 129, 256), ("257..512", 257, 512), (">512", 513, 1 << 30)):
    sel = [t for t in ticks if lo <= t[2] <= hi]
    if not sel:
        continue
    ms = sorted(t[0] for t in sel)
    print(f"  {name}: n {len(sel)} mean_ms {sum(ms) / len(ms):.0f} p50_ms {ms[len(ms) // 2]} "
          f"mean_rows {sum(t[2] for t in sel) / len(sel):.1f} mean_pf_lanes {sum(t[3] for t in sel) / len(sel):.2f} "
          f"mean_pfr {sum(t[4] for t in sel) / len(sel):.1f} mean_dec {sum(t[5] for t in sel) / len(sel):.1f} "
          f"mean_tiles {sum((t[2] + 31) // 32 for t in sel) / len(sel):.1f}")
# tick mix by lanes
mixed = [t for t in ticks if t[3] > 0 and t[5] > 0]
print(f"mixed ticks (pf>0 and dec>0) n {len(mixed)} mean_ms {sum(t[0] for t in mixed) / max(len(mixed), 1):.0f} "
      f"sum_ms {sum(t[0] for t in mixed)} ({sum(t[0] for t in mixed) / max(wall, 1) / 10:.1f}% of wall)")
pf_only = [t for t in ticks if t[3] > 0 and t[5] == 0]
print(f"prefill-only ticks n {len(pf_only)} mean_ms {sum(t[0] for t in pf_only) / max(len(pf_only), 1):.0f} "
      f"sum_ms {sum(t[0] for t in pf_only)}")
dec_only = [t for t in ticks if t[3] == 0]
print(f"decode-only ticks n {len(dec_only)} mean_ms {sum(t[0] for t in dec_only) / max(len(dec_only), 1):.0f} "
      f"sum_ms {sum(t[0] for t in dec_only)}")
print(f"non-tick wall (wall*1000 - tick_ms) {wall * 1000 - tick_ms:.0f} ms")
