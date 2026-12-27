"""Larger-host owner only: frozen owned source checks and candidate runtime.

No toolchain installation or consumer execution. Requires explicitly matched,
already built verification products and an empty private receipt directory.
This script was NOT executed in LAB112.
"""
from pathlib import Path
import argparse,hashlib,json,os,subprocess
a=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
for name in ('baseline-xsh','baseline-xsht','candidate-xsh','candidate-xsht','receipts'):
    p.add_argument('--'+name,type=Path,required=True)
args=p.parse_args(); out=args.receipts.resolve()
assert not out.exists(),'receipt target must be new'
out.mkdir(mode=0o700,parents=True)
tools={mode:{name:str(getattr(args,mode+'_'+name).resolve()) for name in ('xsh','xsht')} for mode in ('baseline','candidate')}
rows=[]
def environment(f,cache='off',forced=False,receipt=None):
    env={k:v for k,v in os.environ.items() if not k.startswith('XSH_')}
    env.update(XSH_MODULE_PATH=str(f),XSH_PREPARED_CACHE=str(cache),XSH_PREPARED_CACHE_VERIFY='1')
    if forced:env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    if receipt:env['XSH_PREPARED_CACHE_RECEIPT']=str(receipt)
    return env
def run(key,cmd,f,env):
    r=subprocess.run(cmd,cwd=f,env=env,capture_output=True,timeout=90)
    (out/(key+'.stdout')).write_bytes(r.stdout)
    (out/(key+'.stderr')).write_bytes(r.stderr)
    (out/(key+'.status')).write_text(str(r.returncode)+'\n')
    return r
def checks(group,fixtures,mode,cases):
    for rec in cases:
        name=rec['name'];key=f'{group}-{mode}-{name}'
        r=run(key,[tools[mode]['xsht'],'check','--format','json',name+'.xsh'],fixtures,environment(fixtures))
        expected=rec[mode]
        ds=[json.loads(line) for line in r.stdout.splitlines()]
        errors=[d for d in ds if d['severity']=='error']
        assert r.returncode==expected,(key,r.returncode,expected)
        if expected==0:assert not errors,key
        else:
            required=rec.get(mode+'_required',rec.get('required_code',''))
            if required:assert any(d['code']==required for d in errors),(key,required)
            if mode=='baseline' and rec['candidate']==0:
                assert errors and all(d['code']=='check.match-value-exhaustive' for d in errors),key
        if mode=='candidate' and rec.get('diagnostic_contains'):
            assert any(rec['diagnostic_contains'] in d['message'] for d in errors),key
        rows.append({'key':key,'status':r.returncode,'diagnostics':ds})
        print(key,r.returncode)
lab105=a/'fixtures/lab105'; new=a/'fixtures/candidate'
prior=json.loads((a/'fixtures/lab105-candidate-checks.json').read_text())
for rec in prior:
    rec['baseline']=rec['expected'];rec['baseline_required']=rec['required']
newcases=json.loads((new/'checks.json').read_text())
for rec in newcases:
    if rec['baseline']==2 and rec['candidate']==0:rec['baseline_required']='check.match-value-exhaustive'
for mode in ('baseline','candidate'):
    checks('lab105',lab105,mode,prior)
    checks('new',new,mode,newcases)
# Unchanged prior non-coverage errors, source spans, codes, notes and labels
# must survive. Coverage messages may change only for genuine closed P2.
index={r['key']:r for r in rows}
for rec in prior:
    name=rec['name'];before=index['lab105-baseline-'+name]['diagnostics'];after=index['lab105-candidate-'+name]['diagnostics']
    if rec['expected']==rec['candidate']:
        if name in ('p2-guard','p2-literal','p2-missing-variant','p2-missing-ok','p2-record-pattern'):
            assert [d for d in before if d['code']!='check.match-value-exhaustive']==[d for d in after if d['code']!='check.match-value-exhaustive'],name
        else:
            assert before==after,name
    # Candidate-specific named missing-variant diagnostic requirements.
    missing={'p2-guard':'Shared','p2-literal':'Shared','p2-missing-variant':'Missing',
             'p2-missing-ok':'Ok','p2-record-pattern':'Record'}.get(name)
    if missing:
        assert any(d['code']=='check.match-value-exhaustive' and missing in d['message'] for d in after),name
# Every executed program was accepted by the corresponding real checker.
for mode,fixtures,name in (
    ('baseline',lab105,'runtime'),('candidate',lab105,'runtime'),
    ('candidate',new,'direct-value-runtime'),
):
    golden=(fixtures/(name+'.expected')).read_bytes()
    for forced in (False,True):
        route='forced' if forced else 'default'
        key=f'{mode}-{name}-{route}-off'
        r=run(key,[tools[mode]['xsh'],name+'.xsh'],fixtures,environment(fixtures,forced=forced))
        assert r.returncode==0 and r.stdout==golden and not r.stderr,key
        print(key,'exact golden')
# Candidate-specific Full cache cold/warm. A fallback miss is NOT a proof
# of warm verification; the exact receipt must show a real verified hit.
for forced in (False,True):
    route='forced' if forced else 'default'
    cache=out/('cache-'+route)
    golden=(new/'direct-value-runtime.expected').read_bytes()
    for phase in ('cold','warm'):
        key='candidate-direct-value-runtime-'+route+'-'+phase
        path=out/(key+'.cache-receipt')
        r=run(key,[tools['candidate']['xsh'],'direct-value-runtime.xsh'],new,environment(new,cache=cache,forced=forced,receipt=path))
        assert r.returncode==0 and r.stdout==golden and not r.stderr,key
        receipt=[json.loads(line) for line in path.read_text().splitlines()]
        assert len(receipt)==1,key
        receipt=receipt[0]
        if phase=='cold':assert receipt['entry']['lookup']=='miss' and receipt['entry']['store']=='stored',key
        else:
            assert receipt['entry']['lookup']=='hit' and receipt['entry']['store']=='none',key
            assert receipt['phases']['full']['count']>=1 and receipt['phases']['proof']['count']==0,key
        print(key,'exact golden and actual cache receipt')
(out/'checker-results.json').write_text(json.dumps(rows,indent=2)+'\n')
(out/'tool-identities.json').write_text(json.dumps({mode:{name:hashlib.sha256(Path(path).read_bytes()).hexdigest() for name,path in pair.items()} for mode,pair in tools.items()},indent=2)+'\n')
print('PASS bounded checker/runtime packet; full project qualification is still required')
