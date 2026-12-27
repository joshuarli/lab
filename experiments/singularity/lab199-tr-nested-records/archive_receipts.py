#!/usr/bin/env python3
"""Archive actual scoped evidence; normalize only the private scratch prefix in product diagnostics."""
from pathlib import Path as P
import hashlib,tarfile,gzip,io,json,sys
R=P(sys.argv[1]).resolve(); out=P(sys.argv[2]).resolve();out.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
notes=[]
for d,archive in [('evidence','receipts-initial.tar.gz'),('combined-evidence','receipts-combined.tar.gz')]:
 idx=[];payload=io.BytesIO()
 with tarfile.open(fileobj=payload,mode='w',format=tarfile.USTAR_FORMAT) as tar:
  for p in sorted((R/d).rglob('*')):
   if not p.is_file():continue
   b=p.read_bytes(); source_sha=sha(b); normalized=b
   if p.name in ('reference.jsonl','scope-reference.jsonl'):
    normalized=b.replace(str(R).encode(),b'<work>')
   if normalized!=b:notes.append(dict(file=str(p.relative_to(R)),raw_sha256=source_sha,normalized_sha256=sha(normalized),normalization='scratch prefix only'))
   name=str(p.relative_to(R));meta=tarfile.TarInfo(name);meta.size=len(normalized);meta.mtime=0;meta.mode=0o644;tar.addfile(meta,io.BytesIO(normalized))
   idx.append(dict(path=name,size=len(normalized),sha256=sha(normalized)))
  b=(json.dumps(idx,sort_keys=True,indent=2)+'\n').encode();meta=tarfile.TarInfo(d+'/FILES.json');meta.size=len(b);meta.mtime=0;meta.mode=0o644;tar.addfile(meta,io.BytesIO(b))
 (out/archive).write_bytes(gzip.compress(payload.getvalue(),mtime=0));print(archive,len(idx),len((out/archive).read_bytes()),sha((out/archive).read_bytes()))
(out/'REFERENCE-NORMALIZATION.json').write_text(json.dumps(notes,sort_keys=True,indent=2)+'\n')
