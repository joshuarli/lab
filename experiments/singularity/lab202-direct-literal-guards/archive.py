#!/usr/bin/env python3
"""Add-only reproducibility archives of frozen inputs and actual receipts."""
from pathlib import Path
import gzip,tarfile,hashlib,io
R=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def make(name,files):
    target=R/name
    assert not target.exists(),target
    raw=io.BytesIO()
    with tarfile.open(fileobj=raw,mode='w') as t:
        for rel in sorted(files):
            data=(R/rel).read_bytes();info=tarfile.TarInfo(rel);info.size=len(data);info.mtime=0;info.mode=0o644;t.addfile(info,io.BytesIO(data))
    target.write_bytes(gzip.compress(raw.getvalue(),mtime=0));print(name,len(files),sum((R/f).stat().st_size for f in files),target.stat().st_size,sha(target.read_bytes()))
if __name__=='__main__':
    frozen=[]
    for line in (R/'INPUTS.sha256').read_text().splitlines():
        h,n=line.split('  ',1);assert sha((R/n).read_bytes())==h;frozen.append(n)
    make('input-packet.tar.gz',frozen+['INPUTS.sha256','PREREG.md','PREREG-ERRATUM.md'])
    evidence=[str(x.relative_to(R)) for x in (R/'evidence').rglob('*') if x.is_file()]
    (R/'RECEIPTS.sha256').write_text(''.join(f'{sha((R/n).read_bytes())}  {n}\n' for n in sorted(evidence)))
    make('receipts.tar.gz',evidence+['RECEIPTS.sha256'])
