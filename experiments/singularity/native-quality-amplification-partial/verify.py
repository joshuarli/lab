from pathlib import Path
import hashlib,json,re
p=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def entries(name):
    return {f:h for h,f in (line.split('  ',1) for line in (p/name).read_text().splitlines())}
for f in ('FROZEN.sha256','AMENDMENT1.sha256','ORACLE-RECEIPTS.sha256','SEMANTIC.sha256'):
    for n,h in entries(f).items(): assert sha((p/n).read_bytes())==h,(f,n)
for a,b,c,marker,h in [('original-kernels.xsh','wrapper.xsh','semantic.xsh',b'proc main() {','e743069c172cc58937c481c9d67d1c02647790a4'),('original-parity.rs','wrapper.rs','semantic.rs',b'fn main() {','056218d46ae958f9422cc5848d036036881ffb87')]:
    raw=(p/a).read_bytes()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==h
    assert raw.count(marker)==1 and (p/c).read_bytes()==raw[:raw.index(marker)]+(p/b).read_bytes()
assert (p/'ORACLE.exit').read_bytes()==b'0\n' and not (p/'ORACLE.stderr').read_bytes()
want=json.loads((p/'ORACLE-EXPECTED.json').read_text())
assert len(want)==7 and sum(len(x['units']) for k,x in want.items() if k!='bounds')==384
assert all(x['sensitivity']['qualified'] and x['sensitivity']['swap_index']==0 for k,x in want.items() if k!='bounds')
raw=entries('ORDINARY-RAW.sha256')
rows=json.loads((p/'ordinary-receipts.json').read_text());by={r['path']:r for r in rows}
assert len(rows)==len(by)==len(raw)==48 and set(by)==set(raw)
for r in rows:
    data=r['text'].encode()
    assert sha(data)==r['normalized_sha256'] and len(data)==r['normalized_bytes']
    assert r['original_sha256']==raw[r['path']]
    assert set(r['aliases'])=={'${FIXTURE}','${PIN}'}
    for a,n in r['aliases'].items(): assert data.count(a.encode())==n
    if not any(r['aliases'].values()):assert r['original_sha256']==r['normalized_sha256'] and r['original_bytes']==r['normalized_bytes']
assert by['semantic-ordinary.exit']['text']=='1\n'
assert "('default.adler.fold65', ('timeout', b'', b''))" in by['semantic-ordinary.stderr']['text']
assert 'PASS exact functional cohort' not in by['semantic-ordinary.stdout']['text']
stems=[]
def child(stem):
    stems.append(stem)
    root='semantic-ordinary-evidence/'+stem
    rec=json.loads(by[root+'.json']['text'])
    for s in ('stdout','stderr'):
        assert rec[s+'_sha256']==raw[root+'.'+s]
    assert 0 < rec['timeout_s']<=15 and rec['AS']==1024**3 and rec['FSIZE']==1024**2
    assert rec['env']['XSH_PREPARED_CACHE']=='off'
    return rec,by[root+'.stdout']['text'],by[root+'.stderr']['text']
for tool in ('xsh','xsht'):
    rec,out,err=child(tool+'-version')
    assert rec['status']==0 and not err and '34d13701b43f9850420efc98e68b0f87bec74565' in out
for route in ('default','forced'):
    rec,out,err=child(route+'.check')
    assert rec['status']==0 and not out and re.fullmatch(r'xsht check: 1 file in [^\n]+\n',err)
    assert rec['env'].get('XSH_INTERNAL_TEST_FORCE_FRAMES')==('1' if route=='forced' else None)
for kernel,folds in [('search',[1,2,64,65]),('adler',[1,2,64])]:
    rec,out,err=child('default.'+kernel+'.units')
    assert rec['status']==0 and not err and out==''.join(f'{j}\t{x}\n' for j,x in enumerate(want[kernel]['units']))
    assert 'XSH_INTERNAL_TEST_FORCE_FRAMES' not in rec['env']
    for n in folds:
        rec,out,err=child(f'default.{kernel}.fold{n}')
        count,fold=want[kernel]['folds'][str(n)]
        assert rec['status']==0 and not err and out==f'{count}\t{fold}\n'
    if kernel=='search':
        rec,out,err=child('default.search.wrong-start')
        count,fold=want[kernel]['sensitivity']['wrong_start']
        assert rec['status']==0 and not err and out==f'{count}\t{fold}\n'
rec,out,err=child('default.adler.fold65')
assert rec['status']=='timeout' and not out and not err
assert rec['argv'][-4:]==['adler','65','17','37']
assert len(stems)==15
assert set(by)=={f'semantic-ordinary-evidence/{s}.{ext}' for s in stems for ext in ('json','stdout','stderr')}|{'semantic-ordinary.stdout','semantic-ordinary.stderr','semantic-ordinary.exit'}
print('PASS partial evidence: 15 children, 128 units, 8 folds, exact timeout HOLD; no further observations')
