#!/usr/bin/env python3
import json,subprocess as sp,sys
from pathlib import Path
root,bin_path=map(Path,sys.argv[1:3])
def run(label,args):
 sp.run([sys.executable,"guard.py",str(root),str(bin_path),label,"default",*args],check=True)
 return (root/label/"stdout").read_bytes()
for n in (1,3,8):
 outputs=[]
 for mode in ("baseline","cert","banked","combined"):
  for strategy in ("each","once"):
   label=f"alloc-{n}-{mode}-{strategy}";p=root/label/"stats.json"
   stdout=run(label,["xsht","runtime-stats","--json",str(p),"prepared_economics.xsh","--","fleet-bytes-cases.json",mode,str(n),strategy])
   d=json.loads(p.read_text());assert d["tracking_active"] and d["status"]==0
   assert not (root/label/"stderr").read_bytes()
   outputs.append(stdout)
 assert len(set(outputs))==1
# Source profile is separate from allocation counter experiment; no timing.
for mode in ("baseline","cert","banked","combined"):
 for strategy in ("each","once"):
  label=f"profile-{mode}-{strategy}";p=root/label/"profile.json"
  stdout=run(label,["xsht","profile","--json",str(p),"--quiet","prepared_economics.xsh","--","fleet-bytes-cases.json",mode,"3",strategy])
  assert stdout==(root/f"alloc-3-{mode}-{strategy}"/"stdout").read_bytes()
  d=json.loads(p.read_text());assert d["execution_status"]==0
  # Incomplete/dropped profile is retained, never used to infer callsites.
  print("profile",mode,strategy,d["complete"],d["completeness"])
