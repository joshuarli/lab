#!/usr/bin/env python3
"""Actual unmodified WC helper reference and complete frozen byte workload."""
import hashlib,json,subprocess as sp,sys
from pathlib import Path
root,bin_dir,source=map(Path,sys.argv[1:4])
cases=json.loads((source/"cases.json").read_text())
assert (source/"manifest.json").read_bytes()==Path("fleet-bytes-manifest.json").read_bytes()
assert (source/"cases.json").read_bytes()==Path("fleet-bytes-cases.json").read_bytes()
def run(label,route,argv):
 sp.run([sys.executable,"guard.py",str(root),str(bin_dir),label,route,*argv],check=True)
 return (root/label/"stdout").read_bytes()
for case in cases:
 label=case["id"]; script=source/(label+".xsh")
 assert hashlib.sha256(script.read_bytes()).hexdigest()==case["source_sha256"]
 for route in ("default","forced"):
  data=run("actual-"+label+"-"+route,route,["xsh",str(script)])
  assert data==case["reference_stdout"].encode()
  assert not (root/("actual-"+label+"-"+route)/"stderr").read_bytes()
for route in ("default","forced"):
 run("fleet-compare-"+route,route,["xsh","compare_modes.xsh","--","fleet-bytes-cases.json"])
assert (root/"fleet-compare-default/stdout").read_bytes()==(root/"fleet-compare-forced/stdout").read_bytes()
for repetitions in (1,3):
 observed=None
 for mode in ("baseline","cert","banked","combined"):
  label=f"economics-{repetitions}-{mode}";report=root/label/"stats.json"
  result=run(label,"default",["xsht","runtime-stats","--json",str(report),"economics_runner.xsh","--","fleet-bytes-cases.json",mode,str(repetitions)])
  metrics=json.loads(report.read_text());assert metrics["tracking_active"] and metrics["status"]==0
  assert not (root/label/"stderr").read_bytes()
  if observed is None:observed=result
  assert observed==result
