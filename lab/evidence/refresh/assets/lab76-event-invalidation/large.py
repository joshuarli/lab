"""Independent, authored deterministic events. Uses unchanged LAB68 full oracle."""
from copy import deepcopy
import json
from pathlib import Path
from reference import host, event, oracle
HERE = Path(__file__).parent

def fixture():
    hosts = [host(f"h{i:03}", f"node-{i:03}", cpu=None if i%13==0 else i%101)
             for i in range(1,81)]
    hosts += [host(f"g{i:03}", f"guest-{i:03}", parent=f"h{i:03}", cpu=i)
              for i in range(1,21)]
    hosts += [host(f"a{i:03}", f"away-{i:03}", status="offline" if i%2 else "stale")
              for i in range(1,9)]
    seq=[]; epoch=0
    def add(kind, text="", n=0, rows=None):
        seq.append(event(kind,text,n,rows))
    def publish(rows):
        nonlocal epoch
        epoch += 1; add("begin",n=epoch); add("complete",n=epoch,rows=rows)
    def field(id,k,v):
        nonlocal hosts
        hosts = [dict(h,**{k:v}) if h["id"]==id else h for h in hosts]
        publish(hosts)
    publish(hosts)
    add("open","h001");add("open","h002")
    # Sparse near/far metric changes while name sorted; no implied query delta API.
    for i in range(12):
        field(f"h{70+i%8:03}","cpu",20+i)
        if i%3==0: field(f"h{1+i%6:03}","cpu",90-i)
    add("page",n=5);add("page",n=1);add("sort","cpu")
    field("h070","cpu",100);field("h071","cpu",None)
    field("h072","cpu",100)
    # Equal names/ranks are stable in input order; reorder must invalidate.
    field("h071","name","node-070");field("h071","cpu",100)
    hosts = list(reversed(hosts));publish(hosts)
    add("sort","name");add("page",n=99);add("search","node-07")
    add("search","");add("toggle","offline");add("toggle","offline")
    # Placement and parent group membership, counts, escaping, hidden dependencies.
    field("h001","status","offline");field("h001","status","online")
    field("g001","parent","h002");field("h002","name","node-002 & <new>")
    add("open","h002");add("open","h002")
    # Deletion and later reinsert requires new logical identity, old cache not reused.
    removed = next(h for h in hosts if h["id"]=="h002")
    hosts=[h for h in hosts if h["id"]!="h002"];publish(hosts)
    reinsert=dict(removed,name="node-002 restored",cpu=77)
    hosts=hosts+[reinsert];publish(hosts)
    # Refresh epochs and transactional validation.
    epoch+=1;add("begin",n=epoch);old_epoch=epoch
    epoch+=1;add("begin",n=epoch)
    add("complete",n=old_epoch,rows=list(reversed(hosts)))
    add("failure","late",n=old_epoch)
    add("failure","active & <fault>",n=epoch)
    epoch+=1;add("begin",n=epoch);add("complete",n=epoch,rows=hosts+[hosts[0]])
    add("complete",n=epoch,rows=hosts)
    add("page",n=0);add("toggle","wrong");add("sort","wrong")
    # Dense administrative change and recovery, prove worst-case conservative fallback.
    keep=[h for h in hosts if h["id"].startswith("g") or h["id"] in {"h001","h002","a001"}]
    publish(keep);publish(hosts)
    add("search","guest");add("search","");add("page",n=2)
    add("page",n=1);add("sort","cpu")
    for i in range(8): field(f"g{i+1:03}","cpu",60+i)
    add("open","h001");add("open","h001")
    return {"events":seq}

if __name__=="__main__":
    data=fixture()
    (HERE/"large-input.json").write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n")
    (HERE/"large-oracle.json").write_text(json.dumps(oracle(data),ensure_ascii=False,separators=(",",":"))+"\n")
    print(len(data["events"]),max(len(e["hosts"]) for e in data["events"]))
