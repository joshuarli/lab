#!/usr/bin/env python3
"""Verify archived LAB205 inputs/receipts without running XSH."""
import base64, hashlib, json, pathlib
root=pathlib.Path(__file__).resolve().parent
frozen=root/"frozen"
sha=lambda b:hashlib.sha256(b).hexdigest()
meta=json.loads((frozen/"metadata.json").read_text())
for filename,info in meta["files"].items():
    data=(frozen/filename).read_bytes()
    assert sha(data)==info["sha256"] and len(data)==info["bytes"], filename
rows=json.loads((frozen/"fixtures.json").read_text())
assert len(rows)==339 and len({r["id"] for r in rows})==339
closure=(frozen/"closure.xsh").read_bytes()
assert sha(closure)=="a52d0b2169ed89260c1990ed18e6b8bfc91510967023d7b907f8cbdf5a629f18"
# Independent stricter incremental oracle, not surrogateescape.
for row in rows:
    data=bytes.fromhex(row["hex"]);clean=[];marked=[];i=0
    while i<len(data):
        for width in range(1,min(4,len(data)-i)+1):
            try: scalar=data[i:i+width].decode("utf-8","strict")
            except UnicodeDecodeError:continue
            if len(scalar)==1:break
        else:width=0
        if width:clean.append(scalar);marked.append(scalar);i+=width
        else:marked.append("X");i+=1
    assert "".join(clean)==row["clean"] and "".join(marked)==row["marked"],row["id"]
    literal='b"'+''.join(f'\\x{b:02x}' for b in data)+'"'
    wrapper=closure.decode()+"\npure main() -> Decoded { decode("+literal+") }\n"
    assert sha(wrapper.encode())==row["wrapper_sha256"]
def raw(name,digest):
    data=(root/name).read_bytes()
    assert sha(data)==digest
    rs=json.loads(data)
    for r in rs:
        for channel in ("stdout","stderr"):
            b=base64.b64decode(r[channel+"_b64"],validate=True)
            assert sha(b)==r[channel+"_sha256"]
            r[channel]=b
    return rs
rs=raw("reference-receipts.json","4b1e6ebe73b59e1560ed835d6049f97c9b080c987f077227f04bbd17e739743a")
assert len(rs)==34
i=0
for batch in range(7):
    expect=[{k:r[k] for k in ("id","clean","marked")} for r in rows[batch*50:(batch+1)*50]]
    name=f"batch-{batch:02}.xsh"
    outputs=[]
    for route in ("normal","forced"):
        c,r=rs[i:i+2];i+=2
        assert c["program"]=="xsht" and c["args"]==["check",name] and c["status"]==0 and c["route"]==route
        assert r["program"]=="xsh" and r["args"]==[name] and r["status"]==0 and not r["stderr"] and r["route"]==route
        assert [json.loads(l) for l in r["stdout"].splitlines()]==expect
        outputs.append(r["stdout"])
    assert outputs[0]==outputs[1]
for name,code in (("wrong-argument","check.type-mismatch"),("wrong-field","check.bare-print-ident"),("wrong-result","check.type-mismatch")):
    for route in ("normal","forced"):
        r=rs[i];i+=1
        assert r["program"]=="xsht" and r["args"]==["check",f"check-only-{name}.xsh"] and r["route"]==route and r["status"]==2 and code.encode() in r["stderr"]
assert i==len(rs)
supp=raw("field-supplement-receipts.json","1070b92c56d23f2a3ed61c4119608b8411d37befd0d435df59859994ec4aea42")
assert len(supp)==2
for r,route in zip(supp,("normal","forced")):
    assert r["program"]=="xsht" and r["route"]==route and r["status"]==2 and not r["stdout"] and b"check.unknown-field" in r["stderr"] and b"not_a_field" in r["stderr"]
    assert sha((frozen/"check-only-field-supplement.xsh").read_bytes())==r["source_sha256"]=="88043ffacf701d19eb111c963a7d7a3e553e0c6684101ff6fdc1273970ef7157"
print("PASS 339 double-oracle rows, 678 actual outputs, 36 process receipts, 8 checker-only refusals")

