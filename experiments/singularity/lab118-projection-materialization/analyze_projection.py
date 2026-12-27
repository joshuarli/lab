#!/usr/bin/env python3
"""Exact per-arm counter and allocation accounting, no inference from timing."""
import hashlib,json,re,sys
from pathlib import Path
root=Path(sys.argv[1])
assert hashlib.sha256(Path("pipeline.xsh").read_bytes()).hexdigest()=="13d2b910e35c26e89b423f28742e019990b4f66ecf075528924b01ffac38b4c3"
def checked(label,expected=0):
 p=root/label
 d=json.loads((p/"summary.json").read_text())
 assert d["rc"]==expected and d["guard"] is None
 for f in ("stdout","stderr"):
    assert hashlib.sha256((p/f).read_bytes()).hexdigest()==d[f+"_sha256"]
 return p
def rows(labels):
 return [json.loads(line) for label in labels for line in (checked(label)/"stdout").read_text().splitlines()]
def describe(rs):
 hold=[dict(id=r["id"],used=4096-r["cert"]["results"][0]["fuel"]["remaining"],reason=r["budget"]["reason"]) for r in rs if not r["budget"]["complete"]]
 complete=sum(bool(r["budget"]["baseline"]) for r in rs)
 status={"success":0,"fault":0,"refuse":0}
 for r in rs:
  result=r["cert"]["results"][0]["fuel"]["result"]
  status["refuse" if not r["cert"]["admitted"] else ("success" if result["ok"] else "fault")]+=1
  assert r["cert"]["results"][0]["fuel"]==r["probe"]["results"][0]["fuel"]==r["replacement"]["results"][0]["fuel"]
  assert r["probe"]["results"]==r["replacement"]["results"]
  assert r["budget"]["probe"]==r["budget"]["replacement"]
  assert [x["fuel"] for x in r["budget"]["baseline"]]==[x["fuel"] for x in r["budget"]["probe"]]
 return dict(cases=len(rs),status=status,complete_prefix_cases=complete,held_prefix=hold,actual_budget_triplets=sum(len(r["budget"]["baseline"]) for r in rs),selected_build_reaches=sum(r["probe"]["results"][0]["materializations"] for r in rs),selected_source_count=sum(r["probe"]["results"][0]["materializations"]>0 for r in rs))
rs={}
for route in ("default","forced"):
 labels=[("first-budget" if route=="default" and i==0 else f"budget-{route}-projection-cases-{i:03d}") for i in range(0,156,25)]
 rs[route]=[rows(labels),rows([f"budget-{route}-data32"]),rows([f"bool-budget-{route}"])]
assert rs["default"]==rs["forced"]
result={key:describe(rs["default"][i]) for i,key in enumerate(("original156","data32","owned_bool4"))}
result["direct_references"]=64
result["owned_bool_direct_references"]=8
result["prior"]={}
pattern=r"cases=(\d+) success=(\d+) runtime=(\d+) budget=(\d+) refusals=(\d+) holds=(\d+) exact_mode_comparisons=(\d+) errors=(\d+)"
tot=[0]*8
for p in root.glob("prior-*/summary.json"):
 line=(checked(p.parent.name)/"stdout").read_text()
 m=re.fullmatch(pattern,line.strip());assert m,line
 tot=[a+int(b) for a,b in zip(tot,m.groups())]
result["prior"]=dict(zip(("cases","success","runtime","budget","refusals","holds","exact_mode_comparisons","errors"),tot))
assert tot[0]==1567 and tot[-1]==0
result["allocation"]=[]
for n in (1,8):
 d={}
 for mode in ("cert","probe","replace"):
  p=checked(f"projection-alloc-{n}-{mode}")
  raw=json.loads((p/"stats.json").read_text())
  assert raw["status"]==0 and raw["tracking_active"]
  d[mode]={k:raw[k] for k in ("construction","execution")}
 comparisons={}
 for before,after in (("cert","probe"),("cert","replace"),("probe","replace")):
  comparisons[f"{after}_over_{before}"]={phase:{metric:100*(d[after][phase][metric]/d[before][phase][metric]-1) for metric in ("alloc_count","alloc_bytes","peak_bytes")} for phase in ("construction","execution")}
 result["allocation"].append(dict(repeat=n,arms=d,relative_percent=comparisons))
print(json.dumps(result,indent=2,sort_keys=True))
