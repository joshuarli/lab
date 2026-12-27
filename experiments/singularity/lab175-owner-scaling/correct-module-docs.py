from pathlib import Path
import hashlib,json,sys
original,corrected=map(Path,sys.argv[1:])
corrected.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha((original/"manifest.json").read_bytes())=="da608048d0e23e295bc971df12ef4aa08e208de063d37913e22720b077339667"
m=json.loads((original/"manifest.json").read_text())
modules=decls=0
for name,v in m["variants"].items():
    for rel,info in v["files"].items():
        b=(original/name/rel).read_bytes();assert len(b)==info["bytes"] and sha(b)==info["sha256"]
        if name in ("M1","M8") and rel.startswith("mods/"):
            assert b.startswith(b"export pure f")
            d=b.count(b"export pure f");assert d in (4,32)
            b=b"##! Owned scalar helper group.\n\n"+b.replace(b"export pure f",b"## Increment once.\nexport pure f")
            assert b.count(b"## Increment once.")==d
            modules+=1;decls+=d
            info.update(bytes=len(b),sha256=sha(b))
        p=corrected/name/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
assert (modules,decls)==(9,64)
(corrected/"manifest.json").write_text(json.dumps(m,indent=2)+"\n")
old=json.loads((original/"manifest.json").read_text())
for name,v in old["variants"].items():
    assert {k:x for k,x in v.items() if k!="files"}=={k:x for k,x in m["variants"][name].items() if k!="files"}
print(sha((corrected/"manifest.json").read_bytes()))
