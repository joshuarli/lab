#!/usr/bin/env python3
"""Derive only archived actual case cohorts without regenerating oracles."""
from pathlib import Path
import hashlib,gzip,base64,json,sys
out=Path(sys.argv[1]);out.mkdir()
here=Path(__file__).resolve().parent
fields=("id","source","oracle","reference_status","reference_stdout","reference_error")
def sha(data):return hashlib.sha256(data).hexdigest()
def ref(folder):
 p=here.parent/folder/"reference.json"
 raw=p.read_bytes() if p.is_file() else gzip.decompress(base64.b64decode(Path(str(p)+".gz.b64").read_text()))
 d=json.loads(raw)
 for row in d:assert row["sha256"]==sha(row["source"].encode())
 return d,sha(raw)
paths=[]
def write(name,rows,n,source_sha):
 for i in range(0,len(rows),n):
  batch=rows[i:i+n];label=f"{name}-{i:03d}"
  raw=(json.dumps([{k:r[k] for k in fields} for r in batch],separators=(",",":"),ensure_ascii=False)+"\n").encode()
  p=out/(label+".json");p.write_bytes(raw)
  paths.append((label,len(batch),sha(raw),source_sha))
raw=(here.parent/"lab103-collections-record/prior47-adjusted.json").read_bytes();assert sha(raw)=="fd0070fcb118a4dc50731217ffbf7b4fe53a6257854443173e78b3f5f5a268c9"
write("prior47",json.loads(raw),47,sha(raw))
raw=gzip.decompress(base64.b64decode((here.parent/"lab83-mini-pipeline/boundary-raw.jsonl.gz.b64").read_text()))
rows=[]
for row in map(json.loads,raw.splitlines()):
 assert row["sha256"]==sha(row["source"].encode())
 r=row["routes"][0]
 oracle=("success" if r["status"]==0 else "runtime") if all(x["matched"] for x in row["routes"]) else "hold"
 rows.append(dict(id=row["id"],source=row["source"],oracle=oracle,reference_status=r["status"],reference_stdout=r["stdout"],reference_error=r["class"]))
assert len(rows)==605
write("boundary605",rows,100,sha(raw))
for name,folder,n,expected in [("prior35","lab89-control-flow",35,35),("wc320","lab95-bytes-library",40,320),("shuf278","lab103-collections-record",35,278)]:
 rows,h=ref(folder);assert len(rows)==expected;write(name,rows,n,h)
assert sum(x[1] for x in paths)==1285
(out/"manifest.tsv").write_text("batch\trows\tsha256\tarchive\n"+"".join("\t".join(map(str,r))+"\n" for r in paths))
print("batches",len(paths),"cases",sum(x[1] for x in paths))
