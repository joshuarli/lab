"""Read-only archived profile verification, no XSH; temporary audit output only."""
from pathlib import Path
import hashlib,tarfile,json,tempfile,shutil,subprocess,sys
p=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def manifest(b):return {n:h for h,n in (line.split('  ',1) for line in b.decode().splitlines())}
def members(name):
    with tarfile.open(p/name,'r:gz') as t:
        out={}
        for m in t.getmembers():
            q=Path(m.name);assert m.isfile() and not q.is_absolute() and '..' not in q.parts and m.name not in out
            out[m.name]=t.extractfile(m).read()
        return out
inputs=members('frozen-inputs.tar.gz');raw=members('normalized-receipts.tar.gz')
assert len(inputs)==22 and len(raw)==8
assert inputs['INPUTS.sha256']==(p/'INPUTS.sha256').read_bytes()
for n,h in manifest(inputs['INPUTS.sha256']).items():assert sha(inputs[n])==h,n
for stem in ('FROZEN.sha256','AMENDMENT.sha256'):
    for n,h in manifest((p/stem).read_bytes()).items():assert sha((p/n).read_bytes())==h,n
old=manifest((p/'RAW.sha256').read_bytes());new=manifest((p/'NORMALIZED-RAW.sha256').read_bytes())
assert old.keys()==new.keys()==raw.keys()
changes={x['file']:x for x in json.loads((p/'PATH-NORMALIZATION.json').read_bytes())['records']};assert len(changes)==2
for n,b in raw.items():
    assert sha(b)==new[n],n
    if n in changes:
        r=changes[n];assert n.endswith('.receipt.json') and r['original_sha256']==old[n] and r['normalized_sha256']==new[n]
        d=json.loads(b);assert sum(x.count('<work-root>') for x in [d['cwd'],*d['command']])==r['path_substitutions'];base=n.removesuffix('.receipt.json')
        assert sha(raw[base+'.stdout'])==d['stdout_sha256'] and sha(raw[base+'.stderr'])==d['stderr_sha256']
    else:assert old[n]==new[n],n
with tempfile.TemporaryDirectory() as t:
    w=Path(t)
    for n,b in {**inputs,**raw}.items():
        q=w/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
    shutil.copyfile(p/'audit.py',w/'audit.py')
    subprocess.run([sys.executable,str(w/'audit.py')],check=True)
    assert (w/'attribution.json').read_bytes()==(p/'attribution.json').read_bytes()
print('exact inputs, original/normalized raw, amendment and derived attribution verified')
