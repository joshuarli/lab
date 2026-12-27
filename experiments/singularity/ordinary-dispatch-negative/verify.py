"""Read-only archive and bounded-negative check; no XSH execution."""
from pathlib import Path
import gzip, hashlib, json, tarfile, re
p=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def manifest(b):
    return {n:h for h,n in (line.split('  ',1) for line in b.decode().splitlines())}
def members(name):
    with tarfile.open(p/name,'r:gz') as t:
        out={}
        for m in t.getmembers():
            q=Path(m.name)
            assert m.isfile() and not q.is_absolute() and '..' not in q.parts and m.name not in out
            out[m.name]=t.extractfile(m).read()
        return out
inputs=members('frozen-inputs.tar.gz')
raw=members('normalized-receipts.tar.gz')
assert len(inputs)==666 and len(raw)==193
for stem in ('INPUTS.sha256','LANDED.sha256','CANDIDATE.sha256'):
    assert inputs[stem]==(p/stem).read_bytes()
for stem in ('INPUTS.sha256','LANDED.sha256'):
    for n,h in manifest(inputs[stem]).items():
        assert sha(inputs[n])==h,n
original=manifest((p/'NEGATIVE-RAW.sha256').read_bytes())
normalized=manifest((p/'NORMALIZED-RAW.sha256').read_bytes())
assert raw.keys()==original.keys()==normalized.keys()
replacements=json.loads((p/'PATH-NORMALIZATION.json').read_bytes())
changed={r['file']:r for r in replacements['records']}
assert len(changed)==replacements['normalized_file_count']==56
for n,b in raw.items():
    assert sha(b)==normalized[n],n
    if n in changed:
        q=changed[n];assert n.endswith('.receipt.json') and q['original_sha256']==original[n] and q['normalized_sha256']==normalized[n]
        d=json.loads(b);assert sum(x.count('<work-root>') for x in [d['cwd'],*d['command']])==q['path_substitutions']
    else:assert original[n]==normalized[n],n
    if n.endswith('.receipt.json'):
        d=json.loads(b);base=n.removesuffix('.receipt.json')
        assert d['status']==0 and d['before']['mem_available_kib']>=1536*1024
        assert sha(raw[base+'.stdout'])==d['stdout_sha256'] and sha(raw[base+'.stderr'])==d['stderr_sha256']
assert all(not n.startswith('evidence/full.') and 'recovery' not in n and 'interruptions' not in n for n in raw)
# Exact candidate reconstructed from the original source (no execution).
a={n.removeprefix('A/'):b for n,b in inputs.items() if n.startswith('A/')}
assert len(a)==24
s=a['pipeline.xsh'];lo=s.index(b'pure execute_function(');hi=s.index(b'pure run_entry(',lo)
body=s[lo:hi]
for old,new in [(b'op in ["str-slice", "str-slice-rest"]',b'op == "str-slice" or op == "str-slice-rest"'),(b'op in ["record-build", "nested-record-build"]',b'op == "record-build" or op == "nested-record-build"')]:
    assert body.count(old)==1
    body=body.replace(old,new)
c=dict(a,pipeline=s[:lo]+body+s[hi:])
# Preserve the ordinary filename, not an additional unnamed source.
c['pipeline.xsh']=c.pop('pipeline')
assert [i+1 for i,(x,y) in enumerate(zip(s.splitlines(),c['pipeline.xsh'].splitlines())) if x!=y]==[1248,1274]
for n,h in manifest(inputs['CANDIDATE.sha256']).items():
    assert sha(c[n.removeprefix('C/')])==h,n
assert sha(c['pipeline.xsh'])=='a063ac8a1e7a6277c44a0f846b17e4b7664f20ed742937a34725973cd3a93d02'
assert raw['evidence/primary-summary.json']==(p/'primary-summary.json').read_bytes()
d=json.loads(raw['evidence/primary-summary.json'])
expected=[('fleet-bytes-cases',136139384,126530712,1604379,1321771,False),('projection-data32',12941512,12469448,112102,98150,False),('schema143-common34',7056528,6815920,58732,51644,True)]
for x,(name,ab,cb,ae,ce,ok) in zip(d,expected):
    assert x['cohort']==name and x['gate_pass']==ok
    for k,A,C in [('alloc_bytes',ab,cb),('alloc_count',ae,ce)]:
        y=x['phases']['run_prepared'][k];assert y['raw']==dict(A1=A,A2=A,B1=C,B2=C)
        assert y['qualified'] and y['aa_spread_pct']==y['bb_spread_pct']==0
        assert abs(y['conservative_reduction_pct']-100*(A-C)/A)<1e-12
    print(name,'bytes reduction',x['phases']['run_prepared']['alloc_bytes']['conservative_reduction_pct'],'events reduction',x['phases']['run_prepared']['alloc_count']['conservative_reduction_pct'],'gate',ok)
assert len(d)==3 and not all(x['gate_pass'] for x in d)
print('exact input, candidate, tailed raw, and bounded negative manifest checks passed')
