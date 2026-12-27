"""Independent full projection and deterministic, authored input events.

No client code, browser or network. Freeze input and oracle before XSH.
The HTML fragment is this study's small logical view, not Stats actual DOM.
"""
from copy import deepcopy
import html
import json
from pathlib import Path
import sys

HERE = Path(__file__).parent
LABELS = ["online", "stale", "offline", "unknown", "no samples", "revoked"]
PAGE_SIZE = 10

def host(id, name, status="online", parent=None, cpu=None):
    return dict(id=id, name=name, status=status, parent=parent, cpu=cpu)

def event(kind, text="", n=0, hosts=None):
    return dict(kind=kind, text=text, n=n, hosts=[] if hosts is None else deepcopy(hosts))

def fixtures():
    roots = [host(f"h{i:02}", f"node-{i:02}", cpu=(i*7 if i < 12 else None))
             for i in range(1, 13)]
    roots += [host("g01", "guest-one", parent="h01", cpu=12),
              host("g02", "guest-two", parent="h02", cpu=23),
              host("z01", "zeta<&\"'", status="offline"),
              host("z02", "zeta-stale", status="stale", cpu=2)]
    seq = []
    add = lambda kind, text="", n=0, hosts=None: seq.append(event(kind,text,n,hosts))
    add("begin",n=1); add("complete",n=1,hosts=roots)
    add("open","h01")
    next_ = deepcopy(roots); next_[1]["cpu"]=91
    add("begin",n=2);add("complete",n=2,hosts=next_)
    next2=deepcopy(next_);next2[11]["cpu"]=88
    add("begin",n=3);add("complete",n=3,hosts=next2)
    add("sort","cpu"); add("page",n=2)
    changed=deepcopy(next2);changed[0]["cpu"]=99;changed[11]["cpu"]=5
    add("begin",n=4);add("complete",n=4,hosts=changed)
    add("search","guest-one");add("search","")
    add("toggle","offline");add("toggle","offline")
    add("sort","name")
    moved=deepcopy(changed);moved[0]["status"]="offline"
    add("begin",n=5);add("complete",n=5,hosts=moved)
    add("begin",n=6);add("begin",n=7)
    add("complete",n=6,hosts=roots)
    add("failure","refresh <failed>& \"'",n=7)
    add("failure","stale fault",n=6)
    add("begin",n=8);add("complete",n=8,hosts=moved+[deepcopy(moved[0])])
    add("complete",n=8,hosts=moved)
    add("page",n=99);add("search","nothing matches")
    add("search","");add("page",n=2)
    small=[h for h in moved if h["id"] in ("h02","h03","h04","g02","z01")]
    add("begin",n=9);add("complete",n=9,hosts=small)
    add("begin",n=10);add("complete",n=10,hosts=moved)
    add("page",n=0)
    return {"events":seq}

def initial():
    return dict(hosts=[],search="",chosen=[],sort="name",page=1,opened=[],
                epoch=0,pending=False,message=None)

def valid_hosts(hosts):
    ids=[h["id"] for h in hosts]
    if len(ids)!=len(set(ids)): return "duplicate-id"
    for h in hosts:
        if not h["id"] or "/" in h["id"] or not h["name"] or h["status"] not in LABELS: return "invalid-host"
        if h["parent"]==h["id"] or (h["cpu"] is not None and not 0<=h["cpu"]<=100): return "invalid-host"
    return None

def step(s,e):
    n,t,k = e["n"],e["text"],e["kind"]
    v=deepcopy(s)
    if k=="begin":
        if n<=s["epoch"]: return s,"rejected",["reject:epoch"]
        fx=([f"cancel:{s['epoch']}"] if s["pending"] else [])+[f"request:{n}"]
        v.update(epoch=n,pending=True,message=None)
        return v,"accepted",fx
    if k in ("complete","failure"):
        if not s["pending"] or n!=s["epoch"]: return s,"stale",[f"stale:{n}"]
        if k=="failure":
            v.update(pending=False,message=t)
            return v,"accepted",[f"error:{n}"]
        fault=valid_hosts(e["hosts"])
        if fault: return s,"rejected",["reject:"+fault]
        v.update(hosts=deepcopy(e["hosts"]),pending=False,message=None)
        return v,"accepted",[f"commit:{n}"]
    if k=="page":
        if n<1:return s,"rejected",["reject:page"]
        v["page"]=n
    elif k=="search":v.update(search=t,page=1)
    elif k=="toggle":
        if t not in LABELS:return s,"rejected",["reject:status"]
        v["chosen"]=([x for x in s["chosen"] if x!=t] if t in s["chosen"] else s["chosen"]+[t])
        v["page"]=1
    elif k=="sort":
        if t not in ("name","cpu"):return s,"rejected",["reject:sort"]
        v["sort"]=t
    elif k=="open":
        v["opened"]=([x for x in s["opened"] if x!=t] if t in s["opened"] else s["opened"]+[t])
    else:return s,"rejected",["reject:event"]
    return v,"accepted",[]

def full(s):
    q=s["search"].strip().lower()
    matching=[h for h in s["hosts"] if (not s["chosen"] or h["status"] in s["chosen"])
              and (not q or q in h["name"].lower() or q in h["id"])]
    online={h["id"] for h in matching if h["status"]=="online"}
    rows=[]; guests={}; away=[]
    for h in matching:
        if h["status"]!="online":away.append(h)
        elif h["parent"] not in online: rows.append(h)
        else: guests.setdefault(h["parent"],[]).append(h)
    if s["sort"]=="cpu":
        rows.sort(key=lambda h:(h["cpu"] is None,-(h["cpu"] or 0),h["name"]))
    else:rows.sort(key=lambda h:h["name"])
    pages=max(1,(len(rows)+PAGE_SIZE-1)//PAGE_SIZE); page=min(s["page"],pages)
    visible=rows[(page-1)*PAGE_SIZE:page*PAGE_SIZE]
    counts=[sum(x["status"]==label for x in s["hosts"]) for label in LABELS]
    escape=lambda t:html.escape(t,quote=True)
    nodes=[]
    def add(key,markup):
        nodes.append(dict(key=key,html=markup))
    summary=f"page {page}/{pages}; total {len(rows)}; all {len(s['hosts'])}; counts "+",".join(map(str,counts))+"; selected "+",".join(s["chosen"])
    add("summary",f'<p data-key="summary">{escape(summary)}</p>')
    if s["pending"]:add("pending",'<p role="status">Loading</p>')
    if s["message"] is not None:add("notice",f'<p role="alert">{escape(s["message"])}</p>')
    def row(h,key,region,count=0,opened=False):
        metric="-" if h["cpu"] is None else str(h["cpu"])
        add(key,f'<article data-key="{escape(key)}" data-host="{escape(h["id"])}" data-region="{region}" data-guests="{count}" data-open="{str(opened).lower()}"><span class="name">{escape(h["name"])}</span><span class="status">{h["status"]}</span><span class="cpu">{metric}</span></article>')
    for h in visible:
        g=guests.get(h["id"],[]);opened=bool(g) and h["id"] in s["opened"]
        row(h,"root/"+h["id"],"root",len(g),opened)
        if opened:
            for child in g:row(child,"guest/"+h["id"]+"/"+child["id"],"guest")
    for h in sorted(away,key=lambda h:h["name"]):row(h,"away/"+h["id"],"away")
    return nodes

def oracle(data):
    s=initial();out=[]
    for i,e in enumerate(data["events"]):
        s,status,effects=step(s,e)
        out.append(dict(event=i,status=status,effects=effects,nodes=full(s)))
    return out

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="generate":
        data=fixtures()
        (HERE/"input.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
        (HERE/"oracle.json").write_text(json.dumps(oracle(data),ensure_ascii=False,indent=2)+"\n")
    else:
        data=json.loads((HERE/"input.json").read_text())
        assert oracle(data)==json.loads((HERE/"oracle.json").read_text())
        print("independent frozen oracle",len(data["events"]),"events")
