#!/usr/bin/env python3
import gzip,hashlib,sys
from pathlib import Path
src,dst=map(Path,sys.argv[1:3]);dst.mkdir(parents=True,exist_ok=False)
rows=[]
for p in sorted(src.rglob("*")):
 if not p.is_file():continue
 rel=p.relative_to(src)
 if any(k in rel.parts for k in ("tmp","cache","home")):continue
 if p.name not in ("stdout","stderr","summary.json","stats.json","ready") and not p.name.endswith((".stdout",".stderr",".status",".console",".json")):continue
 raw=p.read_bytes(); q=dst/(str(rel)+".gz");q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(gzip.compress(raw,mtime=0))
 assert gzip.decompress(q.read_bytes())==raw
 rows.append((hashlib.sha256(raw).hexdigest(),len(raw),str(rel)))
(dst/"manifest.tsv").write_text("sha256\tbytes\tpath\n"+''.join(f"{h}\t{n}\t{r}\n" for h,n,r in rows))
print(len(rows),sum(n for _,n,_ in rows))
