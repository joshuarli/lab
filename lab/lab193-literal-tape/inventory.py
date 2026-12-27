#!/usr/bin/env python3
"""Static receipt-only window inventory. Never invokes XSH or executes bytecode."""
import base64
import gzip
import hashlib
import json
import pathlib
import subprocess
import sys

P = pathlib.Path
PIN = "e01e061c547a8cd46f9dca9ea6d8f51b7c16b5c7"
PIPE = "lab/singularity/convergence/pipeline.xsh"
MIN, MAX = -(1 << 63), (1 << 63)-1
PUSH = {"int", "bool"}
UNARY = {"neg", "not"}
ARITH = {"+", "-", "*", "/", "%"}
ORDER = {"<", "<=", ">", ">="}
EQ = {"==", "!="}
ALLOWED = PUSH | UNARY | ARITH | ORDER | EQ
BRANCH = {"jump", "jump-false-pop", "and-skip", "or-skip", "fallback-skip"}
OTHER = {
    "text", "record-build", "record-field", "variant-build", "result-ok",
    "result-err", "result-try", "result-is-ok", "result-is-err", "list-build",
    "list-len", "list-index", "list-index-end", "list-set", "list-concat",
    "range-step", "bytes", "byte-len", "byte-at", "load", "store", "return", "call",
}
def sha(b): return hashlib.sha256(b).hexdigest()
def can(x): return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
def require(ok, msg):
    if not ok: raise ValueError(msg)
def blob(repo, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", PIN+":"+path])
def pinned(b,h):
    require(sha(b)==h,("pin",sha(b),h)); return b
def decoded(repo,path,h):
    return pinned(gzip.decompress(base64.b64decode(blob(repo,path))),h)
def source_rows(raw):
    rows=json.loads(raw); result={}
    for row in rows:
        require(row["id"] not in result,"duplicate source")
        h=sha(row["source"].encode())
        if "source_sha256" in row: require(h==row["source_sha256"],"source row hash")
        result[row["id"]]=h
    return result
def row_gate(row):
    require(set(row)=={"op","kind","data","arg"} and type(row["arg"]) is int
            and MIN<=row["arg"]<=MAX and isinstance(row["kind"],str)
            and isinstance(row["data"],list)
            and all(type(v) is int and MIN<=v<=MAX for v in row["data"])
            and row["op"] in ALLOWED|BRANCH|OTHER, ("unknown/malformed opcode",row))
def graph(code):
    require(bool(code),"empty function")
    pred=[[] for _ in code]
    for pc,row in enumerate(code):
        row_gate(row)
        op=row["op"]
        if op=="return": succ=[]
        elif op=="jump": succ=[pc+row["arg"]]
        elif op in BRANCH: succ=[pc+1,pc+row["arg"]]
        else: succ=[pc+1]
        for target in succ:
            require(0<=target<len(code),("bad edge",pc,target))
            pred[target].append(pc)
    return pred
def trunc(a,b):
    n=abs(a)//abs(b)
    return -n if (a<0)!=(b<0) else n
def apply_scalar(op,a,b=None):
    if op=="not": return not a, None
    if op=="neg": v=-a
    elif op=="+": v=a+b
    elif op=="-": v=a-b
    elif op=="*": v=a*b
    elif op in {"/","%"}:
        if b==0: return None,"division-by-zero"
        if a==MIN and b==-1: return None,"integer-overflow"
        q=trunc(a,b); v=q if op=="/" else a-q*b
    elif op=="<": return a<b,None
    elif op=="<=": return a<=b,None
    elif op==">": return a>b,None
    elif op==">=": return a>=b,None
    elif op=="==": return a==b,None
    elif op=="!=": return a!=b,None
    else: raise ValueError(op)
    return (v,None) if MIN<=v<=MAX else (None,"integer-overflow")
def eligible(code,pred,start,end):
    if start==0:
        if pred[start]: return None
    elif pred[start] != [start-1] or code[start-1]["op"] in BRANCH: return None
    types=[]; vals=[]; fault=None; nonliteral=False
    for pc in range(start,end):
        row=code[pc];op=row["op"]
        if pc>start and pred[pc]!=[pc-1]: return None
        if op not in ALLOWED or row["data"] or row["kind"]: return None
        if op not in PUSH and row["arg"]!=0: return None
        if op=="int":
            types.append("Int");vals.append(row["arg"]);continue
        if op=="bool":
            if row["arg"] not in [0,1]: return None
            types.append("Bool");vals.append(bool(row["arg"]));continue
        nonliteral=True
        n=1 if op in UNARY else 2
        if len(types)<n: return None
        kinds=types[-n:];args=vals[-n:];del types[-n:];del vals[-n:]
        if op=="not":
            if kinds!=["Bool"]: return None
            out="Bool"
        elif op=="neg":
            if kinds!=["Int"]: return None
            out="Int"
        elif op in EQ:
            if kinds not in (["Int","Int"],["Bool","Bool"]): return None
            out="Bool"
        else:
            if kinds!=["Int","Int"]: return None
            out="Int" if op in ARITH else "Bool"
        value=None
        if fault is None:
            value,error=apply_scalar(op,*args)
            if error: fault={"pc":pc,"horizon":pc-start+1,"error":error}
        types.append(out);vals.append(value)
    if not nonliteral or len(types)!=1: return None
    return {"type":types[0],"length":end-start,
            "fault":fault,"value":None if fault else vals[0]}
def reached_functions(program):
    fs=program["functions"]
    require(fs and all(isinstance(f["code"],list) for f in fs),"invalid admitted function set")
    graphs=[graph(f["code"]) for f in fs]
    for fi,fn in enumerate(fs):
        for r in fn["code"]:
            if r["op"]=="call": require(0<=r["arg"]<fi,"invalid call")
    reach=set();work=[len(fs)-1]
    while work:
        fi=work.pop()
        if fi in reach: continue
        reach.add(fi)
        work.extend(row["arg"] for row in fs[fi]["code"] if row["op"]=="call")
    return reach,graphs
def sig(f): return {k:f[k] for k in ("name","params","return_type")}
def inventory(label,rows,sources,expected):
    require(len(rows)==expected[0] and len({r["id"] for r in rows})==len(rows),("rows",label))
    require(set(sources)=={r["id"] for r in rows},("source IDs",label))
    seen={};windows=[];admitted=0;all_fn=all_rows=reach_fn=reach_rows=0
    eligible_sources=set();eligible_unique=set();unit_windows=set();occ_covered=0;unique_covered=0
    for r in rows:
        source_id=r["id"];p=r["program"]
        require(r.get("source_sha256",sources[source_id])==sources[source_id],"source identity")
        if not p["admitted"]:
            require(p["functions"]==[] and p["schemas"]==[],"malformed refusal"); continue
        admitted+=1
        fs=p["functions"];reach,graphs=reached_functions(p)
        all_fn+=len(fs); all_rows+=sum(len(f["code"]) for f in fs)
        for fi,fn in enumerate(fs):
            if fi not in reach: continue
            code=fn["code"];pred=graphs[fi]
            reach_fn+=1;reach_rows+=len(code)
            unit=sha(can({"fn":fn,"schemas":p["schemas"],"earlier":[sig(f) for f in fs[:fi]]}))
            previous=seen.get(unit)
            local=[];pc=0
            while pc<len(code):
                choice=None
                for stop in range(pc+2,min(pc+16,len(code))+1):
                    w=eligible(code,pred,pc,stop)
                    if w is not None: choice=(stop,w)
                if choice is None: pc+=1;continue
                stop,w=choice
                rowslice=code[pc:stop]
                window_id=sha(can({"fn_signature":sig(fn),"code":rowslice}))
                local.append({"unit":unit,"window_code_signature":window_id,
                    "pc":pc,"end":stop,"rows":rowslice,"summary":w})
                pc=stop
            if previous is None:
                seen[unit]=(len(code),local);unique_covered+=sum(w["summary"]["length"] for w in local)
            else: require(previous==(len(code),local),"dedup disagreement")
            for w in local:
                eligible_sources.add(source_id);eligible_unique.add(unit);unit_windows.add(w["window_code_signature"])
                occ_covered+=w["summary"]["length"]
                windows.append({"source_id":source_id,"source_sha256":sources[source_id],
                    "function_index":fi,"function":fn["name"],**w})
    require(admitted==expected[1],("admitted",label,admitted))
    if len(expected)>2: require((all_fn,all_rows)==expected[2:],("all rows",label,all_fn,all_rows))
    unique_rows=sum(n for n,_ in seen.values())
    return {"label":label,"sources":len(rows),"admitted":admitted,
        "all_function_occurrences":all_fn,"all_instruction_occurrences":all_rows,
        "reachable_function_occurrences":reach_fn,"reachable_instruction_occurrences":reach_rows,
        "reachable_distinct_units":len(seen),"reachable_distinct_unit_rows":unique_rows,
        "eligible_source_ids":sorted(eligible_sources),"eligible_distinct_units":len(eligible_unique),
        "distinct_window_code_signature_units":len(unit_windows),
        "windows":len(windows),"eligible_rows":occ_covered,"dedup_eligible_rows":unique_covered,
        "max_dispatch_reduction_count_not_measured":sum(w["summary"]["length"]-1 for w in windows),
        "fault_windows":sum(w["summary"]["fault"] is not None for w in windows),
        "coverage":occ_covered/reach_rows if reach_rows else 0,
        "dedup_coverage":unique_covered/unique_rows if unique_rows else 0,
        "window_rows":windows}
def main(repo,lab186):
    pinned(blob(repo,PIPE),"d13f6b3f0cefa01f7f9d2a7ca974764413d3e4858dbb056cbbb5b46a1c060a35")
    pinned(blob(repo,"lab/singularity/convergence/schemas.xsh"),"dffe3fb633caec3417c1ab7745bafd06085c61168876aa529f7143aaeee30b13")
    res=[]
    for label,n,path,body,fixture in [
        ("wc10",10,"lab/singularity/convergence/fleet-bytes-cases.json","792b691f51d2ae8f86dfd57e382ab6527b8a21ce37a6edec42b29165d218670c","6e4019e73d48e480895403ceb81547e981ce719f3d1c3e747064b1fe8330c48c"),
        ("count32",32,"experiments/singularity/lab118-projection-materialization/projection-data32.json","15c02d6fff0a4d95f23d506c50a002cb5b47526268d34e321071dc721bd70204","6e7aefe1af86fcaf0ef89ae0b12bae429b1dd24786fef5b5542d94c20e3331bc")]:
        raw=pinned((lab186/f"A1-{label}-profile/stdout").read_bytes(),body)
        require(raw==pinned((lab186/f"A2-{label}-profile/stdout").read_bytes(),body),"receipt A/A mismatch")
        src=source_rows(pinned(blob(repo,path),fixture));rows=[json.loads(x) for x in raw.splitlines()]
        res.append(inventory(label,rows,src,(n,n)))
    raw=decoded(repo,"lab/evidence/refresh/assets/lab143-integrated-schema/result.json.gz.b64","853c9674cee60c70ec60b0834390cc797c796cac604bd1e196481e6f363ffcee")
    current=json.loads(raw)["results"]
    cases=source_rows(pinned(blob(repo,"lab/singularity/convergence/schema143-source35.json"),"8a1d6f526ab9bc842b42f9f244f08e0895338da85ceee6938d5e0e36b821dd04"))
    normalized=[]
    for r in current:
        if "refused" in r: r={**r,"program":{"admitted":False,"reason":r["refused"],"functions":[],"schemas":[],"observer":""}}
        normalized.append(r)
    res.append(inventory("schema35",normalized,cases,(35,28,118,1007)))
    old=decoded(repo,"experiments/singularity/lab140-schema-ownership-audit/actual-ir.jsonl.gz.b64","345c08297893f5d04d9cca2c3aff98b1f86a29076b36d007d8f21807adbddec3")
    historical=[]
    for line in old.splitlines():
        row=json.loads(line)
        require(sha(row["raw"].encode())==row["ir_sha256"],"historical IR hash")
        historical.append({**row,"program":json.loads(row["raw"])})
    prior=source_rows(decoded(repo,"experiments/singularity/lab140-schema-ownership-audit/corpus-sources.json.gz.b64","2dcf6705002a74e6897c0910f07fcebd8bf9e0c214be20418ba45fa9bb3c7897"))
    owned=source_rows(decoded(repo,"experiments/singularity/lab140-schema-ownership-audit/owned-reference/reference.json.gz.b64","b72e05e2d6df3da1aebec431536634a393165fe09e8325151a0ee4daabba6556"))
    require(not (set(prior)&set(owned)),"historical source ID collision");prior.update(owned)
    res.append(inventory("historical150",historical,prior,(150,150,397,6609)))
    tests={r["label"]:(r["eligible_rows"]*20>=r["reachable_instruction_occurrences"]
        and (r["distinct_window_code_signature_units"]>=2 if r["label"] in ("wc10","count32") else len(r["eligible_source_ids"])>=3))
        for r in res[:3]}
    return {"material_gate":tests,"admitted":all(tests.values()),"cohorts":res}
if __name__=="__main__":
    result=main(P(sys.argv[1]),P(sys.argv[2]))
    print(json.dumps(result,sort_keys=True,separators=(",",":"),ensure_ascii=False))
