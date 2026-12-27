#!/usr/bin/env python3
"""Whole exact checked-in public XTS project inputs, no authored corpus."""
from pathlib import Path
import subprocess,hashlib,json,sys
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir()
assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"]).decode().strip()=="da7241273b4f8fc5f8f86f0f6dad70dd20646851"
def sha(b):return hashlib.sha256(b).hexdigest()
body=(Path(__file__).resolve().parent.parent/"lab95-bytes-library/wc-family.xsh").read_bytes()
assert sha(body)=="29d0697aeec1175ab146cdb5e024328812e98ff8eb55ddad50e3d18d186b50fd"
adapter=b"""
pure count_scalars(data: Bytes) -> Int {
  var at = 0
  var total = 0
  while at < data.len() {
    let width = sequence_width(data, at)
    return 0 - 1 when width <= 0
    at += width
    total += 1
  }
  total
}
"""
rows=[];files=[]
for name in ("ambient.d.ts","left.ts","main.ts","right.ts"):
 rel=f"tests/multiple/{name}"
 b=(root/rel).read_bytes()
 assert subprocess.check_output(["git","-C",str(root),"show","HEAD:"+rel])==b
 assert all(c<128 for c in b) # no split through UTF-8 scalar
 files.append(dict(path=rel,bytes=len(b),sha256=sha(b)))
 rejoin=b""
 for i in range(0,len(b),64):
  chunk=b[i:i+64];rejoin+=chunk
  lit='b"'+''.join(f"\\x{c:02x}" for c in chunk)+'"'
  source=body+adapter+f"\npure main() -> Int {{ count_scalars({lit}) }}\nprint main()\n".encode()
  label=f"{name}-{i:03d}"
  fname=label+".xsh";(out/fname).write_bytes(source)
  rows.append(dict(id=label,source=source.decode(),oracle="success",reference_status=0,reference_stdout=f"{len(chunk.decode('utf-8'))}\n",reference_error="success",source_sha256=sha(source),input_offset=i,input_bytes=len(chunk),input_sha256=sha(chunk),path=rel))
 assert rejoin==b
assert sum(f["bytes"] for f in files)==531 and sum(r["input_bytes"] for r in rows)==531
(out/"manifest.json").write_text(json.dumps(dict(files=files,body_sha256=sha(body),adapter_sha256=sha(adapter),cases=[{k:v for k,v in r.items() if k!="source"} for r in rows]),indent=2)+"\n")
(out/"cases.json").write_text(json.dumps(rows,indent=2)+"\n")
print("files",len(files),"exact contiguous cases",len(rows))
