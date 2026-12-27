from pathlib import Path
import hashlib,json,sys
out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
seeds=[-31,0,1,17,1000]
variants={}
sha=lambda b:hashlib.sha256(b).hexdigest()
def helper(i,updates,export=False):
    return ("export " if export else "")+f"pure f{i:03d}(x: Int) -> Int {{\n  var v: Int = x\n"+"  v = v + 1\n"*updates+"  v\n}\n"
def wrapper(calls):
    return "pure run(seed: Int) -> Int {\n  var v: Int = seed\n"+"".join(f"  v = {name}(v)\n" for name in calls)+"  v\n}\n\nprint (json.encode(["+", ".join(f"run({s})" for s in seeds)+"])?)\n"
def freeze(name,n,files,shapes,owner_calls,modules):
    d=out/name;d.mkdir()
    for p,t in files.items():
        dest=d/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(t)
    exp=(json.dumps([s+n for s in seeds],separators=(",",":"))+"\n").encode()
    filespec={p:{"sha256":sha(t.encode()),"bytes":len(t.encode())} for p,t in sorted(files.items())}
    allsrc="".join(files.values())
    assert allsrc.count("pure f")==len(shapes)
    assert allsrc.count("  v = v + 1\n")==sum(shapes)
    assert allsrc.count("  var v: Int = ")==len(shapes)+1
    assert allsrc.count("  v = ")-sum(shapes)==len(owner_calls)
    assert sum(shapes[i] for i in owner_calls)==n
    assert allsrc.count("export pure f")==(len(shapes) if modules else 0)
    variants[name]={"N":n,"static_helper_declarations":len(shapes),"static_updates":sum(shapes),"dynamic_updates_per_seed":n,"direct_helper_call_sites":len(owner_calls),"body_updates_by_owner":shapes,"source_modules":modules,"files":filespec,"expected_stdout":exp.decode(),"expected_stdout_sha256":sha(exp),"expected_stdout_bytes":len(exp)}
for n in (32,128):
    for mode,shapes,calls in (("P",[n],[0]),("S",[1]*n,list(range(n))),("C",[n]+[0]*(n-1),list(range(n))),("R",[1],[0]*n)):
        code="\n".join(helper(i,u) for i,u in enumerate(shapes))+"\n"+wrapper([f"f{i:03d}" for i in calls])
        freeze(f"{mode}{n}",n,{"entry.xsh":code},shapes,calls,0)
for modules in (1,8):
    n=32;span=n//modules
    files={f"mods/m{i:03d}.xsh":"\n".join(helper(j,1,True) for j in range(i*span,(i+1)*span)) for i in range(modules)}
    files["entry.xsh"]="".join(f"use mods.m{i:03d}\n" for i in range(modules))+"\n"+wrapper([f"m{i//span:03d}.f{i:03d}" for i in range(n)])
    freeze(f"M{modules}",n,files,[1]*n,list(range(n)),modules)
order=["P32","S32","C32","R32","M1","M8","P128","S128","C128","R128"]
assert set(order)==set(variants)
(out/"manifest.json").write_text(json.dumps({"seeds":seeds,"order_A":order,"order_B":list(reversed(order)),"variants":variants},indent=2)+"\n")
print(sha((out/"manifest.json").read_bytes()))
