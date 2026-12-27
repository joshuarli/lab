"""Read-only frozen metadata/cost verification. Never runs XSH or the oracle."""
from pathlib import Path
import hashlib,json,sys
p=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def manifest(path):
    return {n:h for h,n in (line.split('  ',1) for line in path.read_text().splitlines())}
for n,h in manifest(p/'PREREG.sha256').items():
    # The public source and official original runtime pins are not vendored.
    if n.startswith('../'):
        assert n in ('../xsh-current/core/lib/system_report.xsh',
                     '../xsh-release4201fdd5-shared/xsh',
                     '../xsh-release4201fdd5-shared/xsht')
        continue
    assert sha((p/n).read_bytes())==h,n
for n,h in manifest(p/'CANDIDATE-HELD.sha256').items():
    assert sha((p/n).read_bytes())==h,n
assert sha((p/'PREREG.sha256').read_bytes())=='65d66e66f8f2054459d271c9a8b6a75e50d6b646d552605a27944633deeb2a95'
assert sha((p/'CANDIDATE-HELD.sha256').read_bytes())=='b53bad765081304157c5f198648f2265713c9c58f6f7976d8241daa937d5116b'
rows=json.loads((p/'private-frozen/slices.json').read_bytes())
expected=(p/'private-frozen/expected-six.xsh').read_bytes()
assert len(rows)==6 and len(expected)==2318
at=0;pieces=[]
for i,r in enumerate(rows):
    q=expected[at:at+r['bytes']];assert sha(q)==r['sha256'] and q.startswith(('pure '+r['name']+'(').encode())
    at+=r['bytes'];pieces.append(q)
    if i<5:assert expected[at:at+1]==b'\n';at+=1
assert at==len(expected) and b'\n'.join(pieces)==expected and sum(map(len,pieces))==2313
# Optional original public source file supplied by reviewer; no network read.
if len(sys.argv)==2:
    b=Path(sys.argv[1]).read_bytes();assert sha(b)=='6bb8f3339e8855392dc77778d7b98793112bfb3f419a4f34949bbaef9b700414'
    assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()=='2f20e3843f811b5c0d1a2a7078e3f670fcde786c'
    original=b.splitlines(keepends=True)
    for r,q in zip(rows,pieces):assert b''.join(original[r['first']-1:r['last']])==q
    print('original public source slices exact')
else:assert len(sys.argv)==1
files={f.name:f for f in (p/'candidate').iterdir()}
assert files.keys()=={'generator.xsh','GUIDE.md'} and all(f.is_file() and not f.is_symlink() for f in files.values())
lengths={n:f.stat().st_size for n,f in files.items()};assert lengths=={'generator.xsh':1522,'GUIDE.md':395}
cost=sum(lengths.values());limit=2313*80//100
assert cost==1917 and limit==1850 and cost>limit
print('frozen six-body bytes=2313, expected-emission bytes=2318')
print(f'first authored bytes={cost}, ceiling={limit}, excess={cost-limit}, reduction_pct={100*(2313-cost)/2313:.9f}, HOLD')
print('frozen metadata exact; no generator, mutation oracle, checker or semantic verification executed')
