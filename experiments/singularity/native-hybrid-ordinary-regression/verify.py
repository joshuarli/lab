from pathlib import Path
import hashlib, json
p = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()

def entries(f):
    return dict((name,h) for h,name in (line.split('  ',1) for line in (p/f).read_text().splitlines()))

for f in ('FROZEN.sha256','INPUTS.sha256','CONTROLLER.sha256'):
    for name,h in entries(f).items():
        assert sha((p/name).read_bytes()) == h, (f,name)
raw = entries('RAW-RECEIPTS.sha256')
rows = json.loads((p/'receipts.json').read_text())
assert len(rows) == 42
by = {r['path']:r for r in rows}
assert len(by) == len(rows)
assert set(raw) == set(by) | {'controller.stdout','controller.stderr','controller.exit'}
for f in ('controller.stdout','controller.stderr','controller.exit'):
    assert sha((p/f).read_bytes()) == raw[f]
assert (p/'controller.exit').read_bytes()==b'0\n'
assert not (p/'controller.stderr').read_bytes()
for r in rows:
    data=r['text'].encode()
    assert sha(data)==r['normalized_sha256'] and len(data)==r['normalized_bytes']
    assert r['original_sha256']==raw[r['path']]
    assert set(r['aliases'])=={'${FIXTURE}','${PIN}'}
    for a,n in r['aliases'].items(): assert data.count(a.encode())==n
    if not any(r['aliases'].values()):
        assert r['original_sha256']==r['normalized_sha256'] and r['original_bytes']==r['normalized_bytes']
    assert r['path'].startswith('evidence/')
def arm(tag):
    root='evidence/'+tag
    rec=json.loads(by[root+'.json']['text'])
    for suffix in ('stdout','stderr'):
        assert rec[suffix+'_sha256']==raw[root+'.'+suffix]
    assert rec['wall_seconds']==5 and rec['AS']==1024**3 and rec['FSIZE']==1024**2
    assert rec['env']['XSH_PREPARED_CACHE']=='off'
    return rec, by[root+'.stdout']['text'], by[root+'.stderr']['text']
for tool in ('xsh','xsht'):
    rec,out,err=arm(tool+'-version')
    assert rec['status']==0 and '34d13701b43f9850420efc98e68b0f87bec74565' in out and not err
for name,w in json.loads((p/'EXPECTED.json').read_text()).items():
    prior=None
    for route in ('default','forced'):
        tag=name+'.'+route
        rec,out,err=arm(tag+'.check')
        assert rec['status']==0 and not out and err.startswith('xsht check: 1 file in ')
        rec,out,err=arm(tag+'.run')
        assert rec['status']==w['status'] and out==w['stdout']
        assert rec['env'].get('XSH_INTERNAL_TEST_FORCE_FRAMES') == ('1' if route=='forced' else None)
        if w['stderr']=='empty': assert not err
        else:
            assert 'err: division-by-zero: division by zero' in err
            assert 'at ${FIXTURE}/fault.xsh:'+w['primary_span'] in err.splitlines()
            assert w['source_line'] in err
        current=(rec['status'],out,err)
        if prior is not None: assert current==prior
        prior=current
print('PASS 14 commands / 42 original raw records, all 6 runtime arms exact')
