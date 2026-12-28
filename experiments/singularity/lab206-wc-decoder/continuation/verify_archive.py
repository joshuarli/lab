"""Metadata and receipt verifier; never extracts or executes target code."""
from pathlib import Path,PurePosixPath
import hashlib,gzip,tarfile,json,re,collections
p=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
entries=json.loads(gzip.decompress((p/'MEMBERS.json.gz').read_bytes()))
assert len(entries)==749 and len({e['path'] for e in entries})==749
expect={e['path']:e for e in entries}
h,n=(p/'ARCHIVE.sha256').read_text().strip().split('  ',1)
assert n=='resumed-v4-receipts.tar.gz' and sha((p/n).read_bytes())==h
data={}
with tarfile.open(p/n,'r:gz') as tar:
    for m in tar:
        q=PurePosixPath(m.name)
        assert m.isfile() and m.mode==0o644 and not q.is_absolute() and '..' not in q.parts and q.as_posix()==m.name
        assert m.name in expect and m.name not in data
        b=tar.extractfile(m).read();e=expect[m.name]
        assert len(b)==m.size==e['normalized_bytes'] and sha(b)==e['normalized_sha256']
        assert b.count(b'${RESUME}')==e['resume_prefix_count'] and b.count(b'${PIN}')==e['pin_prefix_count']
        if not e['resume_prefix_count'] and not e['pin_prefix_count']:
            assert sha(b)==e['original_sha256'] and len(b)==e['original_bytes']
        assert b'/workspace/scratch/' not in b and b'/home/agent/.codex/' not in b
        if m.name.endswith('.stdout.gz'):
            assert b'/workspace/scratch/' not in gzip.decompress(b)
            assert sha(b)==e['original_sha256']
        data[m.name]=b
assert set(data)==set(expect)
assert sha(data['checkpoint/FROZEN.sha256'])=='5b1889e1e62e2ed066ad1ec2fdbaea1db98da84233dd5a947bbc1f03ef239b19'
assert len(data['checkpoint/FROZEN.sha256'].splitlines())==860
assert sha(data['resume.py'])=='f6b1b0da26e8006084489b878b33e51ee84bc869b5cd5bbc3ac92395e57cfc9d'
assert sha(data['resume-tail.py'])=='fb6d8e43b5c5a6e7e6f2533527e498e88506a6a012a36a304b46ce164df54a07'
assert sha(data['tail-projection/MAP.json'])=='4ba07c76416c809dc16493896b917414ade681ddfd92bc5fae03e45516c65f84'
assert sha(data['PRE-TAIL-RAW.sha256'])=='94c3a42862a2f2f3029fb12ff12d62c87a5ef117c427fe01b9a9c65f9148d49f'
for line in data['PRE-TAIL-RAW.sha256'].decode().splitlines():
    h,n=line.split('  ',1);assert expect[n]['original_sha256']==h
source=dict((n,h) for h,n in (l.split('  ',1) for l in data['checkpoint/FROZEN.sha256'].decode().splitlines()))
mapping=json.loads(data['tail-projection/MAP.json'])
assert [x['count'] for x in mapping]==[34,4,35,13,43] and [x['changed'] for x in mapping]==[True]*4+[False]
for x in mapping:
    n=x['name']+'.json';assert source['prior/input/frozen/'+n]==x['original_sha256']
    if x['changed']:
        b=data['tail-projection/'+n];assert sha(b)==x['projection_sha256']
        rows=json.loads(b);assert len(rows)==x['count'] and all(row['oracle']=='census-only' for row in rows)
    else:assert x['projection_sha256']==x['original_sha256']
def audit(d):
    result={}
    for n,b in data.items():
        if not n.startswith(d+'/') or not n.endswith('.json'):continue
        x=json.loads(b)
        if not isinstance(x,dict):continue
        stem=n.removesuffix('.json')
        if 'rc' in x:
            raw=gzip.decompress(data[stem+'.stdout.gz'])
            assert sha(raw)==x['stdout_sha'] and expect[stem+'.stderr']['original_sha256']==x['stderr_sha']
            assert x['guard'] is None and x['low_kib']>=1536*1024
            result[stem]=(x['rc'],raw,data[stem+'.stderr'])
        elif 'status' in x:
            assert x['status']==3 and x['stdout']==x['stderr']==''
            result[stem]=(3,b'',b'')
    return result
a=audit('resumed-evidence');b=audit('tail-evidence')
assert len(a)==209 and collections.Counter(x[0] for x in a.values())=={0:208,3:1}
assert len(b)==36 and collections.Counter(x[0] for x in b.values())=={0:34,3:2}
assert a['resumed-evidence/full-family-cases.prior-census.default'][:2]==(3,b'')
assert b'missing required field oracle' in a['resumed-evidence/full-family-cases.prior-census.default'][2]
assert data['resume.exit']==b'1\n' and data['tail.exit']==b'0\n'
h=[x for n,x in a.items() if '.composed.historical.default' in n]
assert len(h)==35
totals=collections.Counter()
for _,raw,_ in h:totals.update({k.decode():int(v) for k,v in re.findall(rb'(\w+)=(\d+)',raw.splitlines()[-1])})
assert dict(totals)=={'cases':1566,'success':1302,'runtime':189,'budget':2,'refusals':62,'holds':11,'exact_mode_comparisons':4479,'errors':0}
for n,x in a.items():
    if '.composed.historical.default' in n:assert a[n.replace('.default','.forced')]==x
for route in ('default','forced'):
    malformed=b[f'tail-evidence/malformed.{route}'][1]
    assert len(malformed.splitlines())==4
    assert all(not any(r[k] for k in ('certificate','verified','verified_init')) for r in map(json.loads,malformed.splitlines()))
    assert b[f'tail-evidence/outer.candidate.{route}.complete']==(0,b'completed\n',b'')
    assert b[f'tail-evidence/outer.candidate.{route}.signal']==(3,b'',b'')
    for k in ('positive','signal'):assert data[f'tail-evidence/outer.candidate.{route}.{k}.ready']==b'ready'
assert sum(n.startswith('resumed-evidence/wc-') and '.composed.' not in n for n in a)==68
print('PASS 749 members; 245 new child receipts; exact historical aggregate; schema-only failure retained; four check-only and two matched interruptions. No runtime.')
