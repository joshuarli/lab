#!/usr/bin/env python3
"""Deterministic raw archive with per-member size/digest; no changed receipts."""
from pathlib import Path as P
import hashlib,tarfile,gzip,io,json,sys
R=P(sys.argv[1]).resolve();out=P(sys.argv[2]).resolve();out.mkdir(exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
for d,n in [('evidence','receipts-initial.tar.gz'),('combined-evidence','receipts-combined.tar.gz')]:
 payload=io.BytesIO();index=[]
 with tarfile.open(fileobj=payload,mode='w',format=tarfile.USTAR_FORMAT) as tar:
  for p in sorted((R/d).rglob('*')):
   if not p.is_file():continue
   b=p.read_bytes();name=str(p.relative_to(R));meta=tarfile.TarInfo(name);meta.size=len(b);meta.mtime=0;meta.mode=0o644;tar.addfile(meta,io.BytesIO(b));index.append(dict(path=name,size=len(b),sha256=sha(b)))
  b=(json.dumps(index,sort_keys=True,indent=2)+'\n').encode();meta=tarfile.TarInfo(d+'/FILES.json');meta.size=len(b);meta.mtime=0;meta.mode=0o644;tar.addfile(meta,io.BytesIO(b))
 (out/n).write_bytes(gzip.compress(payload.getvalue(),mtime=0));print(n,len(index),(out/n).stat().st_size,sha((out/n).read_bytes()))
