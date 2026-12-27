#!/usr/bin/env python3
"""Publication transport only: remove exactly the private experiment path
prefix from copied raw evidence, preserving originals and per-file hashes.
No code, model, expected oracle or artifact bytes edited.
"""
from pathlib import Path
import tarfile,gzip,hashlib,io,json,re
R=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
private=str(R).encode();replacement=b'/LAB203_WORK'
original=R/'receipts.tar.gz'
assert sha(original.read_bytes())=='61d660df95790ec2014527c659eec01880ab9bb9f6dcb5d31d32706d9c0bcfd3'
files={};changed=[]
with tarfile.open(original,'r:gz') as t:
    for m in t.getmembers():
        assert m.isfile() and not m.name.startswith('/') and '..' not in Path(m.name).parts and not m.mode&0o111
        data=t.extractfile(m).read();assert data==(R/m.name).read_bytes()
        n=data.count(private)
        if n:
            assert '/evidence/' in '/'+m.name or m.name.startswith('evidence/')
            data.decode('utf-8')
            out=data.replace(private,replacement)
            assert out.count(replacement)==n
            changed.append(dict(path=m.name,original_sha256=sha(data),normalized_sha256=sha(out),replacements=n))
        else:out=data
        assert private not in out
        files[m.name]=out
assert len(changed)==16,len(changed)
manifest=''.join(f'{sha(v)}  {n}\n' for n,v in sorted(files.items())).encode()
record=json.dumps(dict(original_archive_sha256=sha(original.read_bytes()),replacement='/LAB203_WORK',affected_files=changed,unchanged_files=len(files)-len(changed),note='Only private absolute workspace prefix replaced in copied UTF-8 diagnostic/log text. Original data and hashes unchanged; independent audit ran original receipts.'),indent=2,sort_keys=True).encode()+b'\n'
(R/'PUBLIC-RECEIPTS.sha256').write_bytes(manifest);(R/'NORMALIZATION.json').write_bytes(record)
files['PUBLIC-RECEIPTS.sha256']=manifest;files['NORMALIZATION.json']=record
buf=io.BytesIO()
with tarfile.open(fileobj=buf,mode='w') as t:
    for name,data in sorted(files.items()):
        info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0;t.addfile(info,io.BytesIO(data))
archive=R/'receipts-public.tar.gz';assert not archive.exists();archive.write_bytes(gzip.compress(buf.getvalue(),mtime=0))
print('normalized',len(changed),'files, replacements',sum(x['replacements'] for x in changed),'archive files',len(files),'sha',sha(archive.read_bytes()))
