#!/usr/bin/env python3
"""Archive immutable input and actual raw evidence. No execution of past
workload or product, and no private git repository metadata, binaries or
credentials enter the archives. Verified official product rehydrated separately.
"""
from pathlib import Path
import gzip,tarfile,hashlib,io
R=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def check(manifest):
    names=[]
    for ln in (R/manifest).read_text().splitlines():
        h,n=ln.split('  ',1);assert sha((R/n).read_bytes())==h,n;names.append(n)
    return names

def archive(name,files):
    target=R/name;assert not target.exists()
    raw=io.BytesIO();files=sorted(set(files))
    with tarfile.open(fileobj=raw,mode='w') as t:
        for rel in files:
            assert not rel.startswith('product/') and '.git' not in Path(rel).parts,rel
            data=(R/rel).read_bytes();info=tarfile.TarInfo(rel);info.size=len(data);info.mtime=0;info.mode=0o644;t.addfile(info,io.BytesIO(data))
    target.write_bytes(gzip.compress(raw.getvalue(),mtime=0));print(name,len(files),sum((R/f).stat().st_size for f in files),target.stat().st_size,sha(target.read_bytes()))

if __name__=='__main__':
    original=check('INPUTS.sha256');first=check('amendment/INPUTS.sha256');second=check('amendment2/INPUTS.sha256')
    check('amendment/original-receipts.sha256');check('amendment2/prior-amendment-receipts.sha256')
    archive('input-packet.tar.gz',[n for n in original if not n.startswith('product/')]+first+second+['INPUTS.sha256','PREREG.md','amendment/INPUTS.sha256','amendment/PREREG-AMENDMENT.md','amendment2/INPUTS.sha256','amendment2/PREREG-AMENDMENT.md'])
    receipts=[]
    for prefix in ('evidence','amendment/evidence','amendment2/evidence'):
        receipts.extend(str(p.relative_to(R)) for p in (R/prefix).rglob('*') if p.is_file())
    W=R/'amendment2/actual-work'
    for stage in sorted(W.glob('stage-*-*')):
        if stage.is_dir():receipts.extend(str(p.relative_to(R)) for p in stage.rglob('*') if p.is_file())
    for n in ('ci-cases.json','incumbent-cases.json','modules/incumbent-stage.xsh','fixture-repo/bootstrap/xsh-runtime.lock','fixture-repo/src/buildlib/xsh/tool_cache.xsh'):
        x=W/n;assert x.is_file(),x;receipts.append(str(x.relative_to(R)))
    manifest='RECEIPTS.sha256'
    (R/manifest).write_text(''.join(f'{sha((R/n).read_bytes())}  {n}\n' for n in sorted(set(receipts))))
    archive('receipts.tar.gz',receipts+[manifest])
