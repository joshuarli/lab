#!/usr/bin/env python3
import hashlib,json,os,pathlib,subprocess,re
P=pathlib.Path
W=P.cwd()/'lab71-checker-context'
F=json.loads((W/'fixtures.json').read_text())
D=W/'source';R=W/'raw'
assert D.is_dir() and R.is_dir()

X=P.cwd()/'singularity-mir-trancheA-cases-4201fdd5/release4201-bin/xsht'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(X.read_bytes())=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
def write(name,key):
    p=D/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(F[key])
for f in ['schema.xsh','lib/common.xsh','argshared.xsh']: assert (D/f).read_text()==F[f]
TIMING = r'xsht check: 1 file in [0-9]+\.[0-9]{2}s \(thread time by stage: discover [0-9]+\.[0-9]{2}s(?:, load [0-9]+\.[0-9]{2}s)?(?:, check [0-9]+\.[0-9]{2}s)?(?:, lower [0-9]+\.[0-9]{2}s)?\)\n'
def strip_summary(text):
    assert re.fullmatch(TIMING,text), repr(text)
    return ''
def mem():
    k=int(next(l.split()[1] for l in P('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))
    assert k>=1572864;return k
def source_manifest():
    return {str(p.relative_to(D)):sha(p.read_bytes()) for p in sorted(D.rglob('*.xsh'))}
def invoke(case,kind,argv):
    before=mem()
    p=subprocess.run([str(X),*argv],cwd=D,env={'PATH':'/usr/bin:/bin','LANG':'C','XSH_PREPARED_CACHE':'off','XSH_MODULE_PATH':'.'},capture_output=True,timeout=30)
    after=mem()
    stem=R/f'{case}-{kind}'
    P(str(stem)+'.stdout').write_bytes(p.stdout)
    P(str(stem)+'.stderr').write_bytes(p.stderr)
    P(str(stem)+'.receipt').write_text(json.dumps({'status':p.returncode,'mem_before_kib':before,'mem_after_kib':after,'argv':argv})+'\n')
    return p
frozen=(R/'results.json').read_bytes()
(R/'results-before-correction.json').write_bytes(frozen)
records=json.loads(frozen)
assert set(records)=={'A'}
assert records['A']['stderr']==(R/'A-check.stderr').read_text()
records['A']['stderr']=strip_summary(records['A']['stderr'])
def run(case,entry='main.xsh'):
    inputs=source_manifest()
    (R/f'{case}-sources.json').write_text(json.dumps(inputs,sort_keys=True)+'\n')
    g=invoke(case,'graph',['module-graph','--root',str(D),'--entry',entry])
    c=invoke(case,'check',['check','--format','json',entry])
    assert source_manifest()==inputs
    diags=[json.loads(l) for l in c.stdout.splitlines()]
    record={'graph_status':g.returncode,'check_status':c.returncode,'graph':json.loads(g.stdout) if g.returncode==0 else None,'diagnostics':diags,'stderr':strip_summary(c.stderr.decode()),'source_manifest':inputs}
    records[case]=record
    (R/'results.json').write_text(json.dumps(records,sort_keys=True)+'\n')
    print(case,'graph',g.returncode,'check',c.returncode,'diagnostics',[(x.get('code'),x.get('file'),x.get('start_line'),x.get('message')) for x in diags],flush=True)
    if g.returncode==0: assert not g.stderr
    return record
def setup(root='root-a',peer='peer-a'):
    write('main.xsh',root);write('peer.xsh',peer)
assert source_manifest()==records['A']['source_manifest']
a=records['A']
assert a['graph_status']==0 and a['check_status']==0 and not a['diagnostics'] and not a['stderr'],a
setup(root='root-b');b=run('B')
setup(peer='peer-b');c=run('C')
setup();main=D/'main.xsh';orig=main.read_text();assert orig.count('[fs]')==1
main.write_text(orig.replace('[fs]','[]'));d=run('D')
setup();write('lib/schema.xsh','shadow-bad-type');e=run('E')
write('lib/schema.xsh','shadow-malformed');f=run('F')
(D/'lib/schema.xsh').unlink();setup();g=run('G')
write('args-main.xsh','args-root-text');h=run('H','args-main.xsh')
write('args-main.xsh','args-root-bytes');i=run('I','args-main.xsh')
write('args-main.xsh','args-root-text');j=run('J','args-main.xsh')
for r in (b,c):
    assert r['graph']==a['graph'] and r['check_status']==0 and not r['diagnostics'] and not r['stderr']
    assert all(r['source_manifest'][x]==a['source_manifest'][x] for x in ['lib/common.xsh','schema.xsh'])
assert d['graph']==a['graph'] and d['check_status']==2
assert any(x['code']=='check.effect-violation' and x['file'].endswith('main.xsh') for x in d['diagnostics'])
assert e['graph_status']==0 and e['check_status']==2
assert any(x['code']=='check.type-mismatch' and x['file'].endswith('lib/common.xsh') for x in e['diagnostics'])
common=next(x for x in e['graph']['modules'] if x['path']=='lib/common.xsh')
assert common['imports']==[{'name':'schema','resolution':'file','path':'lib/schema.xsh'}],common
assert f['graph_status']==2 and f['check_status']==2 and f['diagnostics']
assert any(x.get('file','').endswith('lib/schema.xsh') for x in f['diagnostics'])
assert g==a
assert h['graph_status']==0 and h['check_status']==0 and not h['diagnostics'] and not h['stderr']
assert i['graph']==h['graph'] and i['check_status']==2
assert all(i['source_manifest'][x]==h['source_manifest'][x] for x in ['argshared.xsh','schema.xsh'])
assert any(x['code']=='check.type-mismatch' and x['file'].endswith('argshared.xsh') and 'List[Str]' in json.dumps(x) and 'List[Bytes]' in json.dumps(x) and x['start_line']==4 for x in i['diagnostics'])
assert j==h
for case,base in [('G','A'),('J','H')]:
    for kind in ('graph','check'):
        for channel in ('stdout','stderr'):
            one=(R/f'{case}-{kind}.{channel}').read_bytes(); two=(R/f'{base}-{kind}.{channel}').read_bytes()
            if kind=='check' and channel=='stderr':
                assert strip_summary(one.decode())==strip_summary(two.decode())
            else: assert one==two
(R/'gate-status').write_text('all 10 cases pass\n')
