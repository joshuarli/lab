#!/usr/bin/env python3
"""Separate, prospectively frozen mixed-scalar source controls."""
import hashlib,json,subprocess as sp,sys
from pathlib import Path
root,bin_path=map(Path,sys.argv[1:3])
cases=Path("projection-bool4.json")
expected=Path("projection-bool4-expected.json")
assert hashlib.sha256(cases.read_bytes()).hexdigest()=="63d57be3cc34cea824ea46c7f2c848e8e1d7f0255deef567d913a9645838ca3d"
assert hashlib.sha256(expected.read_bytes()).hexdigest()=="fc08588272f76ac4ca0a31ff14b7d7e9afd0485108a820721b0ae3e0a48fbfbc"
wants=json.loads(expected.read_text())
def invoke(label,route,cmd,want=0):
    p=sp.run([sys.executable,"guard.py",str(root),str(bin_path),label,route,*cmd],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    d=json.loads((root/label/"summary.json").read_text())
    assert p.returncode==want and d["rc"]==want and d["guard"] is None,(label,d)
    print(label,flush=True)
    return (root/label/"stdout").read_bytes(),(root/label/"stderr").read_bytes()
for route in ("default","forced"):
    for row in json.loads(cases.read_text()):
        p=root/"bool4-source";p.mkdir(exist_ok=True)
        script=p/(row["id"]+".xsh")
        script.write_text(row["source"])
        stdout,stderr=invoke(f"bool-reference-{route}-{row['id']}",route,["xsh",str(script)],row["reference_status"])
        assert stdout.decode()==row["reference_stdout"]
        if row["reference_status"]==0:assert not stderr
        else:assert b"overflow" in stderr.lower(),stderr
    plan,_=invoke(f"bool-plans-{route}",route,["xsh","projection_plan_report.xsh","--",str(cases)])
    for line in plan.splitlines():
        r=json.loads(line);assert sum(len(s["arguments"]) for s in json.loads(r["plan"]))==wants[r["id"]]
    invoke(f"bool-ir-{route}",route,["xsh","export_certificates.xsh","--",str(cases)])
    raw,_=invoke(f"bool-budget-{route}",route,["xsh","projection_compare.xsh","--",str(cases)])
    for line in raw.splitlines():
        r=json.loads(line)
        assert r["budget"]["complete"] and r["probe"]["results"][0]["materializations"]==wants[r["id"]]
