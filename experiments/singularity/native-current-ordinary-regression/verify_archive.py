"""Check the immutable archive and safe regular-member manifest; no extraction or runtime."""
from pathlib import Path,PurePosixPath
import hashlib,tarfile
p=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
want={}
for line in (p/'MEMBERS.tsv').read_text().splitlines():
    n,z,h=line.split('\t');assert n not in want;want[n]=(int(z),h)
h,n=(p/'ARCHIVE.sha256').read_text().strip().split('  ',1)
assert n=='receipts.tar.gz' and sha((p/n).read_bytes())==h
seen={}
with tarfile.open(p/n,mode='r:gz') as tar:
    for m in tar:
        q=PurePosixPath(m.name)
        assert m.isfile() and m.mode==0o644 and not q.is_absolute() and '..' not in q.parts and q.as_posix()==m.name
        assert m.name in want and m.name not in seen
        assert m.size==want[m.name][0]
        b=tar.extractfile(m).read()
        assert b'\0' not in b and b'/workspace/scratch/' not in b and b'/home/agent/.codex/' not in b
        seen[m.name]=(len(b),sha(b))
assert seen==want
print(f'PASS {len(seen)} exact regular members, {sum(z for z,h in seen.values())} bytes; no extraction or runtime')
