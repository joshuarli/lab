from pathlib import Path
import hashlib,json,sys
original,corrected=map(Path,sys.argv[1:])
corrected.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha((original/"manifest.json").read_bytes())=="6ae8a255bf5579e825634d8fd3168d53705e59aea50050ed30da696624d3f5d2"
m=json.loads((original/"manifest.json").read_text())
for name,variant in m["variants"].items():
    for rel,info in variant["files"].items():
        b=(original/name/rel).read_bytes()
        assert len(b)==info["bytes"] and sha(b)==info["sha256"]
        if rel=="entry.xsh":
            assert b.count(b"pure run(")==1 and b.count(b"run(")==6
            b=b.replace(b"run(",b"run_value(")
            assert b.count(b"print (json.encode([")==1 and b.endswith(b"])?)\n")
            b=b.replace(b"print (json.encode([",b"let result = [")[:-5]+b"]\nprint (json.encode(result)?)\n"
            assert b.count(b"run_value(")==6 and b.count(b"print (json.encode(result)?)")==1
            assert b.count(b"  v = v + 1\n")==sum(variant["body_updates_by_owner"]) if variant["source_modules"]==0 else b.count(b"  v = v + 1\n")==0
            info.update(bytes=len(b),sha256=sha(b))
        p=corrected/name/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
(corrected/"manifest.json").write_text(json.dumps(m,indent=2)+"\n")
old=json.loads((original/"manifest.json").read_text())
for name,v in old["variants"].items():
    assert {k:x for k,x in v.items() if k!="files"}=={k:x for k,x in m["variants"][name].items() if k!="files"}
print(sha((corrected/"manifest.json").read_bytes()))
