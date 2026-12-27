from pathlib import Path
import hashlib,json,sys
out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
seeds=[-31,0,1,17,1000];N=64
expected=(json.dumps([s+N for s in seeds],separators=(",",":"))+"\n").encode()
def helper(i):
    return f"pure f{i:03d}(x: Int) -> Int {{\n  var v: Int = x\n  v = v + 1\n  v\n}}\n"
def body(owner):
    count=1 if owner=="R" else N
    calls=[0]*N if owner=="R" else list(range(N))
    return "\n".join(helper(i) for i in range(count))+"\npure run_value(seed: Int) -> Int {\n  var v: Int = seed\n"+"".join(f"  v = f{i:03d}(v)\n" for i in calls)+"  v\n}\n\nlet result = ["+", ".join(f"run_value({s})" for s in seeds)+"]\nprint (json.encode(result)?)\n"
variants={}
order=[]
for width in (0,64,256):
    for owner in ("R","S"):
        suffix=body(owner).encode()
        prefix_extra="".join(f"let lab_pad_{i:03d}: Int = {i}\n" for i in range(width))
        for trigger in ("I","M"):
            tag=f"{owner}{trigger}{width:03d}";decl="let" if trigger=="I" else "var"
            prefix=f"{decl} lab_capture_trigger: Int = 0\n"+prefix_extra+"\n"
            code=prefix.encode()+suffix
            count=1 if owner=="R" else N
            assert code.count(b"pure f")==count and code.count(b"pure run_value(")==1 and code.count(b"run_value(")==6
            assert code.count(b"  v = v + 1\n")==count and code.count(b"  v = f")==N
            assert code.count(b"var lab_capture_trigger:")==int(trigger=="M") and code.count(b"lab_capture_trigger")==1
            assert code.count(b"let lab_pad_")==width and code.count(b"lab_pad_")==width
            assert code.endswith(suffix) and code.count(b"  var v: Int = ")==count+1
            d=out/tag;d.mkdir();(d/"entry.xsh").write_bytes(code)
            variants[tag]={"N":N,"owner_shape":owner,"mutability_trigger":trigger,"visible_width_padding":width,"static_helper_declarations":count,"declared_functions":count+1,"static_updates":count,"dynamic_updates_per_seed":N,"direct_helper_call_sites":N,"root_inert_declarations":width+1,"actual_unused_names":width+1,"body_sha256":sha(suffix),"files":{"entry.xsh":{"sha256":sha(code),"bytes":len(code)}},"expected_stdout":expected.decode(),"expected_stdout_sha256":sha(expected),"expected_stdout_bytes":len(expected)}
            order.append(tag)
        i=(out/f"{owner}I{width:03d}"/"entry.xsh").read_bytes();m=(out/f"{owner}M{width:03d}"/"entry.xsh").read_bytes()
        assert len(i)==len(m) and i.replace(b"let lab_capture_trigger:",b"var lab_capture_trigger:",1)==m
for owner in ("R","S"):
    for trigger in ("I","M"):
        baseline=(out/f"{owner}{trigger}000"/"entry.xsh").read_bytes()
        for width in (64,256):
            d=(out/f"{owner}{trigger}{width:03d}"/"entry.xsh").read_bytes()
            assert b"".join(l for l in d.splitlines(keepends=True) if not l.startswith(b"let lab_pad_"))==baseline
assert len(order)==12
(out/"manifest.json").write_text(json.dumps({"seeds":seeds,"order_A":order,"order_B":list(reversed(order)),"variants":variants},indent=2)+"\n")
print(sha((out/"manifest.json").read_bytes()))
