#!/usr/bin/env python3
"""Deterministic allocation and exact source callsite analysis, no times."""
from pathlib import Path
import json,hashlib,sys
root=Path(sys.argv[1]);source=Path("pipeline.xsh").read_bytes()
assert hashlib.sha256(source).hexdigest()=="14a2efaad95d977ad059620977f061d3d0916cbf59c0ca561370009382b97591"
out={"source_sha256":hashlib.sha256(source).hexdigest(),"allocation_pairs":[],"profiles":[]}
for n in (1,3,8):
 for mode in ("baseline","cert","banked","combined"):
  arms={k:json.loads((root/f"alloc-{n}-{mode}-{k}"/"stats.json").read_text()) for k in ("each","once")}
  a,b=arms["each"],arms["once"];assert a["status"]==b["status"]==0 and a["tracking_active"] and b["tracking_active"]
  assert (root/f"alloc-{n}-{mode}-each"/"stdout").read_bytes()==(root/f"alloc-{n}-{mode}-once"/"stdout").read_bytes()
  pair={"repeat":n,"mode":mode,"each":a["execution"],"once":b["execution"],"construction_each":a["construction"],"construction_once":b["construction"]}
  pair["relative_pct"]={k:100*(b["execution"][k]/a["execution"][k]-1) for k in ("alloc_count","alloc_bytes","peak_bytes")}
  out["allocation_pairs"].append(pair)
for mode in ("baseline","cert","banked","combined"):
 for strategy in ("each","once"):
  p=root/f"profile-{mode}-{strategy}"/"profile.json";data=json.loads(p.read_text())
  assert data["complete"] and data["completeness"]["dropped"]==data["completeness"]["omitted_path_calls"]==0 and data["execution_status"]==0
  item={"mode":mode,"strategy":strategy,"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"scope":{},"scalar_rebox_sites":[]}
  for name in ("execute_source_batch","compile","prepare_mode","generate_init","verify_init","authenticate_shape","verify_function","run_prepared","execute_function","slot_layout"):
   rows=[s for s in data["sites"] if s["name"]==name and s["file"]=="pipeline.xsh"]
   item["scope"][name]={k:sum(s[k] for s in rows) for k in ("calls","alloc_count","alloc_bytes")}
  for s in data["sites"]:
   if s["file"]!="pipeline.xsh" or s["name"] not in ("int_value","bool_value"):continue
   loc=s["call_site_span"];assert loc["file"]=="pipeline.xsh"
   text=source[loc["start"]:loc["end"]].decode()
   if "slots[address.column]" in text:
    item["scalar_rebox_sites"].append(dict(text=text,span=loc,calls=s["calls"],alloc_count=s["alloc_count"],alloc_bytes=s["alloc_bytes"]))
  out["profiles"].append(item)
print(json.dumps(out,indent=2,sort_keys=True))
