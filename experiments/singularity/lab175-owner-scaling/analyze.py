from pathlib import Path
import hashlib,json,sys
root=Path(sys.argv[1]); manifest=json.loads(Path(sys.argv[2]).read_text()); rows=json.loads((root/"rows.json").read_text())
assert len(rows)==40 and (root/"done").exists()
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
    data[name]={"shape":{"owners":variant["static_helper_declarations"]+1,"static_updates":variant["static_updates"],"dynamic_updates":variant["dynamic_updates_per_seed"],"direct_helper_calls":variant["direct_helper_call_sites"],"modules":variant["source_modules"],"source_bytes":sum(x["bytes"] for x in variant["files"].values())},"phase":vals,"frontend":frontend}
def compare(a,b):
    d={}
    for phase in ("construction",*phases):
        d[phase]={}
        for m in metrics:
            al,ah=data[a]["phase"][phase][m]["range"];bl,bh=data[b]["phase"][phase][m]["range"]
            d[phase][m]={"ratio_bounds":[al/bh,ah/bl] if bl>0 else None,"nonoverlap": "higher" if al>bh else "lower" if ah<bl else "overlap","absolute_interval":[al-bh,ah-bl]}
    return d
contrasts={f"{a}/{b}":compare(a,b) for n in (32,128) for a,b in ((f"S{n}",f"P{n}"),(f"S{n}",f"C{n}"),(f"S{n}",f"R{n}"),(f"R{n}",f"P{n}"))}
contrasts["M8/M1"]=compare("M8","M1")
growth={f"{a}128/{a}32":compare(a+"128",a+"32") for a in ("P","S","C","R")}
summary={"actual_processes":{"plain":10,"stats":20,"frontend":10},"min_available_kib":min(r["guard"]["minimum_kib"] for r in rows),"metrics":data,"contrasts":contrasts,"two_level_growth":growth}
print(json.dumps(summary,indent=2))
