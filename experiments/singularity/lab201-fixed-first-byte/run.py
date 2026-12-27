#!/usr/bin/env python3
"""LAB201 single-factor trial; no untrusted execution or host mutation."""
import csv
import gzip
import hashlib
import json
import os
import pathlib as p
import resource
import re
import subprocess as sp
import sys
import tarfile
import time

ROOT = p.Path(__file__).resolve().parent
BINARY = ROOT.parent/'xsh-release4201fdd5-shared'
ARCHIVE = ROOT.parent/'singularity198-private/receipts-isolated.tar.gz'
COMPOSED = ROOT.parent/'singularity198-private/receipts-composition.tar.gz'
AWAY = ('fleet-bytes-cases','projection-data32','schema143-source35')
ENV = dict(os.environ, XSH_PREPARED_CACHE='off')
ENV.pop('XSH_INTERNAL_TEST_FORCE_FRAMES', None)
sha=lambda b:hashlib.sha256(b).hexdigest()

def limit():
    resource.setrlimit(resource.RLIMIT_AS, (1536*1024**2,1536*1024**2))

def guard_resources():
    available=int(next(x.split()[1] for x in p.Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
    assert available>=1536*1024,('insufficient memory',available)

def exec_one(name, cwd, argv, route='default', expected=0):
    guard_resources()
    env=ENV.copy()
    if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    result=sp.run(['nice','-n','10',*map(str,argv)], cwd=cwd, env=env,
                  capture_output=True,timeout=180,preexec_fn=limit)
    (ROOT/'evidence'/f'{name}.stdout.gz').write_bytes(gzip.compress(result.stdout,mtime=0))
    (ROOT/'evidence'/f'{name}.stderr').write_bytes(result.stderr)
    print(name,result.returncode,len(result.stdout),sha(result.stdout),flush=True)
    assert result.returncode==expected,(name,result.returncode,result.stderr)
    if argv[0]==BINARY/'xsht' and argv[1]=='check':
        assert not result.stdout and re.fullmatch(rb'xsht check: [^\n]+\n',result.stderr),(name,result.stdout,result.stderr)
    else:
        assert not result.stderr,(name,result.stderr)
    return result.stdout

def ref(name):
    with tarfile.open(ARCHIVE,'r:gz') as t:
        return t.extractfile(name).read()

def ref_composed(name):
    with tarfile.open(COMPOSED,'r:gz') as t:
        return t.extractfile(name).read()

def verify():
    assert sha(ARCHIVE.read_bytes())=='f913890c6658407dbb3dfd64e2d7144c542448d9ca31490166f7f27d150a893a'
    assert sha(COMPOSED.read_bytes())=='d48fda8301483710f1ff27cb043fedb8f71c4a321f88d0bd836b4480e810cc03'
    assert sha((BINARY/'xsh').read_bytes())=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
    assert sha((BINARY/'xsht').read_bytes())=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
    assert sha((ROOT/'candidate/lexer.xsh').read_bytes())=='bd4ed552d91eed4b369fea0c1fc1927416461f9f58d143b3ca8620efa0a9b770'
    for line in (ROOT/'input-manifest.sha256').read_text().splitlines():
        digest,path=line.split('  ',1)
        assert sha((ROOT/path).read_bytes())==digest,(path,digest)

def semantic_gate():
    for mode in ('baseline','candidate'):
        for script in ('pipeline','lexer','lex_compare','prefix_compare'):
            exec_one(f'{mode}-check-{script}',ROOT/mode,[BINARY/'xsht','check','--format','json',script+'.xsh'])
    for mode in ('probe-base','probe-candidate'):
        exec_one(f'{mode}-check-fixed_compare',ROOT/mode,[BINARY/'xsht','check','--format','json','fixed_compare.xsh'])
    for route in ('default','forced'):
        for mode in ('probe-base','probe-candidate'):
            out=exec_one(f'{mode}.{route}.fixed',ROOT/mode,[BINARY/'xsh','fixed_compare.xsh','--',ROOT/'frozen/fixed-actual.json'],route)
            rows=[json.loads(x) for x in out.splitlines()]
            expected=json.loads((ROOT/'frozen/fixed-actual.json').read_bytes())
            assert len(rows)==len(expected)==4402
            assert all(x['id']==c['id'] and x['actual']==c['want'] for x,c in zip(rows,expected))
        for c,script in [('lexical-controls','lex_compare.xsh'),('independent-lex','lex_compare.xsh'),('prefix-actual','prefix_compare.xsh')]:
            for mode in ('baseline','candidate'):
                out=exec_one(f'{c}.{mode}.{route}',ROOT/mode,[BINARY/'xsh',script,'--',ROOT/'frozen'/f'{c}.json'],route)
                assert out==gzip.decompress(ref_composed(f'{c}.{route}.composition.stdout.gz'))

def profile_row(f):
    assert f['complete'] and f['execution_status']==0 and f['completeness']['dropped']==f['completeness']['omitted_path_calls']==0
    idx={i for i,x in enumerate(f['sites']) if x['name']=='prefix_at' and x['file']=='numeric.xsh'}
    fixed={i for i,x in enumerate(f['sites']) if x['name']=='fixed_at' and x['file']=='lexer.xsh'}
    edge=[e for e in f['edges'] if e['caller'] in fixed and e['callee'] in idx]
    children={e['callee'] for e in edge}
    assert idx and fixed and edge and fixed.isdisjoint(children)
    root=[s for i,s in enumerate(f['sites']) if i not in {e['callee'] for e in f['edges']}]
    return dict(fixed_prefix_calls=sum(f['sites'][i]['calls'] for i in children),fixed_prefix_inclusive=sum(f['sites'][i]['alloc_bytes'] for i in children),profile_root_bytes=sum(x['alloc_bytes'] for x in root),fixed_sites=len(fixed),fixed_prefix_sites=len(children),prefix_edges=edge)

def economics():
    rows=[]
    for c in AWAY:
        observations=[];expected=None
        for label,mode in [('A1','baseline'),('B1','candidate'),('B2','candidate'),('A2','baseline')]:
            stats=ROOT/'evidence'/f'{c}.{label}.stats.json'
            out=exec_one(f'{c}.{label}.stats',ROOT/mode,[BINARY/'xsht','runtime-stats','--json',stats,ROOT/mode/'measure.xsh','--',ROOT/'frozen'/f'{c}.json','whole'])
            if expected is None:expected=out
            assert out==expected
            d=json.loads(stats.read_bytes());assert d['status']==0 and d['tracking_active']
            profile=ROOT/'evidence'/f'{c}.{label}.profile.json'
            profout=exec_one(f'{c}.{label}.profile',ROOT/mode,[BINARY/'xsht','profile','--json',profile,'--quiet','measure.xsh','--',ROOT/'frozen'/f'{c}.json','whole'])
            assert profout==out
            f=json.loads(profile.read_bytes())
            obs=dict(label=label,execution=d['execution'],profile=profile_row(f))
            observations.append(obs)
        a=[x['execution'] for x in observations if x['label'][0]=='A'];b=[x['execution'] for x in observations if x['label'][0]=='B']
        allocation=100*(1-max(x['alloc_bytes'] for x in b)/min(x['alloc_bytes'] for x in a))
        peak=100*(max(x['peak_bytes'] for x in b)/min(x['peak_bytes'] for x in a)-1)
        aa=100*abs(a[0]['alloc_bytes']-a[1]['alloc_bytes'])/min(x['alloc_bytes'] for x in a)
        row=dict(cohort=c,observations=observations,alloc_reduction_pct=allocation,peak_increase_pct=peak,aa_spread_pct=aa)
        rows.append(row);(ROOT/'evidence/economics.json').write_text(json.dumps(rows,indent=2)+'\n')
        print('economics',c,allocation,peak,aa,flush=True)
    ok=all(x['alloc_reduction_pct']>=10 and x['peak_increase_pct']<=5 and x['aa_spread_pct']<=2 for x in rows[:2])
    ok=ok and rows[2]['alloc_reduction_pct']>=-1 and rows[2]['aa_spread_pct']<=2 and rows[2]['peak_increase_pct']<=5
    assert ok,('registered gate failed: negative, archive and stop',rows)

def full():
    with (ROOT/'evidence/full-comparison.jsonl').open('w') as record:
        for row in csv.DictReader((ROOT/'historical-cases.tsv').open(),delimiter='\t'):
            file=row['file'];source=ROOT/'historical'/file
            assert sha(source.read_bytes())==row['sha256']
            out=exec_one(f'{file}.full',ROOT/'candidate',[BINARY/'xsh','full_compare.xsh','--',source])
            expected=gzip.decompress(ref_composed(f'{file}.composed.historical.stdout.gz'))
            same=out==expected
            result=dict(file=file,count=int(row['count']),same=same,sha256=sha(out),summary=out.splitlines()[-1].decode())
            record.write(json.dumps(result,sort_keys=True)+'\n');record.flush()
            assert same,(file,result)
    # Current LAB194 donor family/explicit-budget and type/fuel receipts.
    for name in ('full-family-cases','extension-controls','preregistered-cases','feature-cases','additional-controls-final'):
        for budget in (4096,16384):
            for route in ('default','forced'):
                script='qualify_additional.xsh' if name=='additional-controls-final' else 'qualify_family.xsh'
                out=exec_one(f'{name}.{budget}.{route}',ROOT/'candidate',[BINARY/'xsh',script,'--',ROOT/'frozen'/f'{name}.json',budget],route)
                assert out==gzip.decompress(ref_composed(f'{name}.{budget}.{route}.composition.stdout.gz'))
    for script in ('fuel_controls.xsh','type_controls.xsh'):
        for route in ('default','forced'):
            out=exec_one(f'{script}.{route}',ROOT/'candidate',[BINARY/'xsh',script],route)
            assert out==gzip.decompress(ref_composed(f'{script}.{route}.composition.stdout.gz'))
    # Fresh matched selected complete Programs/fuel arms on combined compiler;
    # do not use isolated old selected receipts where current typed semantics can differ.
    for c in (*AWAY,'refusal-controls'):
        for route in ('default','forced'):
            a,b=[exec_one(f'{c}.{mode}.fuel.{route}',ROOT/mode,[BINARY/'xsh','fuel_compare.xsh','--',ROOT/'frozen'/f'{c}.json'],route) for mode in ('baseline','candidate')]
            assert a==b
def interrupts():
    # Existing outer runner, exact owned source input; signal only the process
    # just spawned by this test, after its private readiness marker.
    for mode in ('baseline','candidate'):
        cwd=ROOT/mode
        (cwd/'fleet-bytes-cases.json').write_bytes((ROOT/'frozen/fleet-bytes-cases.json').read_bytes())
        for route in ('default','forced'):
            positive=ROOT/'evidence'/f'{mode}.{route}.positive.ready'
            if positive.exists(): positive.unlink()
            out=exec_one(f'outer.{mode}.{route}.complete',cwd,[BINARY/'xsh','interrupt_runner.xsh','--','once',positive],route)
            assert positive.read_text()=='ready' and out==b'completed\n'
    observations=[]
    for route in ('default','forced'):
        for mode in ('baseline','candidate'):
            cwd=ROOT/mode
            ready=ROOT/'evidence'/f'{mode}.{route}.signal.ready'
            if ready.exists():ready.unlink()
            env=ENV.copy()
            if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
            guard_resources()
            proc=sp.Popen(['nice','-n','10',str(BINARY/'xsh'),'interrupt_runner.xsh','--','once',str(ready)],cwd=cwd,env=env,stdout=sp.PIPE,stderr=sp.PIPE,preexec_fn=limit)
            try:
                deadline=time.monotonic()+20
                while not ready.exists() and proc.poll() is None and time.monotonic()<deadline:time.sleep(.005)
                assert ready.exists() and proc.poll() is None,(mode,route,'no readiness')
                time.sleep(.02)
                assert proc.poll() is None,(mode,route,'completed before signal')
                proc.terminate()
                out,err=proc.communicate(timeout=20)
                obs=dict(mode=mode,route=route,status=proc.returncode,stdout=out.decode(errors='replace'),stderr=err.decode(errors='replace'))
                observations.append(obs);print(obs,flush=True)
                assert proc.returncode!=0 and b'completed' not in out
            finally:
                if proc.poll() is None:proc.kill();proc.communicate()
    for route in ('default','forced'):
        a,b=(x for x in observations if x['route']==route)
        assert (a['status'],a['stdout'],a['stderr'])==(b['status'],b['stdout'],b['stderr']),(a,b)
    (ROOT/'evidence/interrupts.json').write_text(json.dumps(observations,indent=2)+'\n')

if __name__=='__main__':
    verify()
    {'semantic':semantic_gate,'economics':economics,'full':full,'interrupts':interrupts}[sys.argv[1]]()
