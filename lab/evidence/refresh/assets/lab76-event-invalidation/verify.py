"""Independent patch application and reference result/identity checks.

A mutant must fail the semantic oracle or the independent patch identity
rule. The validator never runs XSH, browser, services or product code.
"""
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
expected=json.loads((HERE/"oracle.json").read_text())

class Divergence(Exception):
    pass

def require(ok, category, step, detail):
    if not ok:raise Divergence(f"{category} event={step}: {detail}")

def verify(path):
    records=[json.loads(line) for line in Path(path).read_text().splitlines()]
    require(len(records)==len(expected),"count",-1,"number of transitions")
    work=[]
    total={}
    full={}
    operations={}
    active_instances={}
    next_instance=0
    for want,got in zip(expected,records):
        i=want["event"]
        for field in ("event","status","effects"):
            require(got[field]==want[field],"transition",i,field)
        require(got["nodes"]==want["nodes"],"logical-view",i,"ordered keys/fragment bytes")
        require(got["full_equal"],"full-differential",i,"candidate vs full projection")
        prior_ids={n["key"] for n in work}
        target_ids={n["key"] for n in want["nodes"]}
        require(len(prior_ids)==len(work) and len(target_ids)==len(want["nodes"]),"identity",i,"duplicate logical key")
        retained=prior_ids & target_ids
        retained_instances={k:active_instances[k] for k in retained}
        for p in got["patches"]:
            k,kind=p["key"],p["kind"]
            a,b=p["from"],p["to"]
            operations[kind]=operations.get(kind,0)+1
            if kind=="remove":
                require(k not in retained,"identity",i,"retained key removed: "+k)
                require(0<=a<len(work) and work[a]["key"]==k,"patch",i,"bad remove")
                work.pop(a);del active_instances[k]
            elif kind=="insert":
                require(k in target_ids and k not in prior_ids and k not in active_instances,"identity",i,"invalid remount: "+k)
                require(0<=b<=len(work),"patch",i,"bad insert")
                work.insert(b,dict(key=k,html=p["html"]))
                active_instances[k]=next_instance;next_instance+=1
            elif kind=="move":
                require(k in retained and 0<=a<len(work) and work[a]["key"]==k,"identity",i,"bad move")
                node=work.pop(a)
                require(0<=b<=len(work),"patch",i,"bad move destination")
                work.insert(b,node)
            elif kind=="update":
                require(0<=b<len(work) and a==b and work[b]["key"]==k,"patch",i,"bad update")
                require(work[b]["html"]!=p["html"],"patch",i,"no-op update")
                work[b]=dict(key=k,html=p["html"])
            else:raise Divergence(f"patch event={i}: unknown op {kind}")
        require(work==want["nodes"],"patch",i,"patched output != independent full oracle")
        require(all(active_instances[k]==v for k,v in retained_instances.items()),"identity",i,"retained instance changed")
        if want["status"] in ("stale","rejected"):
            require(not got["patches"],"transaction",i,"publication after noncommit")
        for k,v in got["counters"].items():total[k]=total.get(k,0)+v
        for k,v in got["full_counters"].items():full[k]=full.get(k,0)+v
    return dict(events=len(records),candidate=total,full=full,patches=operations)

if __name__=="__main__":
    try:print(json.dumps(verify(sys.argv[1]),sort_keys=True))
    except Divergence as e:
        print(str(e))
        sys.exit(3)
