from pathlib import Path
import base64,gzip,hashlib,json,sys
d=Path(sys.argv[1]);out=Path(sys.argv[2])
ps=[*sorted((d/"raw").iterdir()),d/"rows.json",d/"done"]
assert all(p.is_file() and not p.is_symlink() for p in ps)
h=lambda b:hashlib.sha256(b).hexdigest()
entries={str(p.relative_to(d)):{"size":p.stat().st_size,"sha256":h(p.read_bytes()),"bytes_b64":base64.b64encode(p.read_bytes()).decode()} for p in ps}
wire=(json.dumps(entries,sort_keys=True,separators=(",",":"))+"\n").encode()
packed=gzip.compress(wire,compresslevel=9,mtime=0)
(out/"actual-evidence.json.gz.b64").write_bytes(base64.b64encode(packed)+b"\n")
(out/"evidence-manifest.json").write_text(json.dumps({"entries":len(entries),"decoded_sha256":h(wire),"gzip_sha256":h(packed),"raw_files":{p:{"size":e["size"],"sha256":e["sha256"]} for p,e in entries.items()}},indent=2)+"\n")
check=json.loads(gzip.decompress(base64.b64decode((out/"actual-evidence.json.gz.b64").read_bytes())))
for name,e in check.items():
    b=base64.b64decode(e["bytes_b64"]);assert len(b)==e["size"] and h(b)==e["sha256"] and b==(d/name).read_bytes()
print(f"exact {len(entries)} files, raw archive {len(wire)} bytes, compressed {len(packed)} bytes, SHA256 {h(wire)}")
