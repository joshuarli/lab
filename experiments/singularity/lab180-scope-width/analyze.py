from pathlib import Path
import hashlib,json,sys
root=Path(sys.argv[1]); manifest=json.loads(Path(sys.argv[2]).read_text()); rows=json.loads((root/"rows.json").read_text())
assert len(rows)==48 and (root/"done").exists()
phases=("project_parse_load_exclusive","check_solve_fact_build_exclusive","declaration_publication_exclusive","lower_verify_install_exclusive","preparation_other_exclusive")
metrics=("alloc_count","alloc_bytes")
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
for r in rows:
    assert r["rc"]==0 and r["stderr_bytes"]==0 and r["guard"]["abort"] is None
    for kind in ("stdout","stderr"):assert digest(root/"raw"/(r["tag"]+(".out" if kind=="stdout" else ".err")))==r[kind+"_sha256"]
    if r["kind"]!="frontend":assert r["stdout_sha256"]==manifest["variants"][r["variant"]]["expected_stdout_sha256"]
data={};raw=root/"raw"
for name in manifest["order_A"]:
    pair=[json.loads((raw/(name+"-"+arm+".stats.json")).read_text()) for arm in ("A","B")]
    for arm,d in zip(("A","B"),pair):
        r=next(r for r in rows if r["tag"]==name+"-"+arm)
        assert digest(raw/(name+"-"+arm+".stats.json"))==r["report_sha256"] and r["validator"] is True
        assert (raw/(name+"-"+arm+".validator.out")).read_text()=="true\n"
        assert all(sum(d["allocation_by_phase"][p][m] for p in phases)==d["construction"][m] for m in metrics)
    vals={}
    for phase in (*phases,"construction"):
        vals[phase]={}
        for m in metrics:
            samples=[(d["construction"] if phase=="construction" else d["allocation_by_phase"][phase])[m] for d in pair]
            vals[phase][m]={"samples_A_B":samples,"range":[min(samples),max(samples)],"max_over_min":max(samples)/min(samples) if min(samples)>0 else None}
    frontend=next(r for r in rows if r["tag"]==name+"-frontend")["logical_diagnostic_counters"]
    variant=manifest["variants"][name]
    data[name]={"shape":{"owners":variant["declared_functions"],"width":variant["visible_width_padding"],"mutability_trigger":variant["mutability_trigger"],"static_updates":variant["static_updates"],"dynamic_updates":variant["dynamic_updates_per_seed"],"direct_helper_calls":variant["direct_helper_call_sites"],"root_inert_declarations":variant["root_inert_declarations"],"source_bytes":sum(x["bytes"] for x in variant["files"].values())},"phase":vals,"frontend":frontend}
def interval(terms,phase,metric):
    lo=hi=0
    for coeff,tag in terms:
        a,b=data[tag]["phase"][phase][metric]["range"]
        lo+=coeff*(a if coeff>0 else b)
        hi+=coeff*(b if coeff>0 else a)
    return [lo,hi]
def measured(terms):
    return {p:{m:interval(terms,p,m) for m in metrics} for p in ("construction",*phases)}
def delta(owner,trigger,width):
    return [(1,f"{owner}{trigger}{width:03d}"),(-1,f"{owner}{trigger}000")]
def width_owner(trigger,width):
    return delta("S",trigger,width)+[(-c,n) for c,n in delta("R",trigger,width)]
changes={f"{owner}{t}{w:03d}-000":measured(delta(owner,t,w)) for owner in ("R","S") for t in ("I","M") for w in (64,256)}
d={f"{t}{w:03d}":measured(width_owner(t,w)) for t in ("I","M") for w in (64,256)}
interaction={str(w):measured(width_owner("M",w)+[(-c,n) for c,n in width_owner("I",w)]) for w in (64,256)}
trigger_effect={f"{owner}{w:03d}":measured([(1,f"{owner}M{w:03d}"),(-1,f"{owner}I{w:03d}")]) for owner in ("R","S") for w in (0,64,256)}
summary={"actual_processes":{"plain":12,"stats":24,"frontend":12},"min_available_kib":min(r["guard"]["minimum_kib"] for r in rows),"metrics":data,"width_deltas":changes,"width_owner_interactions":d,"conditional_width_owner_interactions_M_minus_I":interaction,"simple_mutability_trigger_effects":trigger_effect}
print(json.dumps(summary,indent=2))
