#!/usr/bin/env python3
"""Freeze LAB205-owned inputs and an independent UTF-8 surrogateescape oracle."""
import hashlib, json, pathlib, re, sys

out=pathlib.Path(sys.argv[1])
wc=pathlib.Path(sys.argv[2]).read_bytes()
prefix_raw=pathlib.Path(sys.argv[3]).read_bytes()
fleet_raw=pathlib.Path(sys.argv[4]).read_bytes()
sha=lambda b: hashlib.sha256(b).hexdigest()
git=lambda b: hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
assert git(wc)=="44eb7b58229a95cefb40d80cae5b04ca0c963990"
assert sha(fleet_raw)=="6e4019e73d48e480895403ceb81547e981ce719f3d1c3e747064b1fe8330c48c"
closure=b"".join(wc.splitlines(keepends=True)[96:170])
assert closure.startswith(b"type Decoded =") and closure.endswith(b"}\n")
assert closure.count(b"\npure ")==4
rows=[]
def add(id,data,provenance):
    assert 0<=len(data)<=64
    decoded=data.decode("utf-8","surrogateescape")
    invalid=lambda ch: 0xdc80<=ord(ch)<=0xdcff
    clean="".join(c for c in decoded if not invalid(c))
    marked="".join("X" if invalid(c) else c for c in decoded)
    assert all(not 0xd800<=ord(c)<=0xdfff for c in clean+marked)
    literal='b"'+''.join(f'\\x{b:02x}' for b in data)+'"'
    wrapper=closure.decode()+"\npure main() -> Decoded { decode("+literal+") }\n"
    rows.append({"id":id,"hex":data.hex(),"source":provenance,"clean":clean,"marked":marked,"wrapper_sha256":sha(wrapper.encode())})
prefix=json.loads(prefix_raw)
for x in prefix:
    if x.get("kind")=="success" and "bytes" in x:
        add("lab95:"+x["id"],bytes(x["bytes"]),{"kind":"previous-owned-input","fixture":x["id"],"old_source_sha256":x["sha256"]})
assert len(rows)==305
fleet=json.loads(fleet_raw)
for x in fleet:
    m=re.search(r'count_scalars\(b"((?:\\x[0-9a-f]{2})*)"\)',x["source"])
    assert m
    data=bytes.fromhex(m.group(1).replace("\\x",""))
    assert sha(data)==x["input_sha256"] and len(data)==x["input_bytes"]
    add("fleet:"+x["id"],data,{"kind":"pinned-XTS-original-bytes","path":x["path"],"offset":x["input_offset"],"input_sha256":sha(data)})
assert len(rows)==315
for id,hexstr in [
    ("empty",""),("literal-X","58"),("bom","efbbbf"),("nul-invalid-X","00ff580080"),
    ("valid-mixed","41c2a2e282acf09f988058"),("surrogate","eda080"),("overlong","c0afe080aff08080af"),
    ("short-2","c2"),("short-3","e282"),("short-4","f09f98"),("out-of-range","f4908080f5808080"),
    ("invalid-between","41e28242"),("restart","e2c2a2"),("ff-then-valid","ffffc2a258"),
    ("consecutive-inside","41fffe42f09f9880ff43"),("literal-X-invalid","58ff5858"),
    ("scalar-max","f48fbfbf"),("boundary-after-error","ffe0a080ed9fbf"),
    ("repeated-valid","c2a2c2a258"),("split-invalid","f0908041f0908080"),
    ("noncharacter","efbfbeefbfbf"),("leading-continuations","8081c2a280"),
    ("nul-and-bom","00efbbbf00"),("newlines","0d0aff0a58")]:
    add("owned:"+id,bytes.fromhex(hexstr),{"kind":"owned-decoder-specific"})
assert len(rows)==339 and len({x["id"] for x in rows})==339
data=(json.dumps(rows,ensure_ascii=True,indent=2)+"\n").encode()
(out/"closure.xsh").write_bytes(closure)
(out/"fixtures.json").write_bytes(data)
# Use bounded independently checker-visible source batches. Each row has its
# own exact call and record-valued JSON observation; no external I/O in decode.
for i in range(0,len(rows),50):
    src=closure.decode()+"\n"
    for j,x in enumerate(rows[i:i+50]):
        literal='b"'+''.join(f'\\x{b:02x}' for b in bytes.fromhex(x["hex"]))+'"'
        src+=f'let d{j} = decode({literal})\nprint ${{json.encode({{id: {json.dumps(x["id"])}, clean: d{j}.clean, marked: d{j}.marked}})?}}\n'
    (out/f"batch-{i//50:02}.xsh").write_bytes(src.encode())
controls={
    "wrong-argument":'\nprint decode("x")\n',
    "wrong-field":'\nlet value = decode(b"x")\nprint value.not_a_field\n',
    "wrong-result":'\npure main() -> Int { decode(b"x") }\nprint main()\n',
}
for id,s in controls.items():
    (out/f"check-only-{id}.xsh").write_bytes(closure+s.encode())
metadata={"wc_git_blob":git(wc),"wc_sha256":sha(wc),"closure_sha256":sha(closure),"lab95_fixture_sha256":sha(prefix_raw),"fleet_fixture_sha256":sha(fleet_raw),"rows":len(rows),"files":{p.name:{"sha256":sha(p.read_bytes()),"bytes":p.stat().st_size} for p in sorted(out.iterdir()) if p.name.endswith((".xsh",".json")) and p.name!="metadata.json"}}
(out/"metadata.json").write_text(json.dumps(metadata,indent=2)+"\n")
print(json.dumps(metadata,indent=2))

