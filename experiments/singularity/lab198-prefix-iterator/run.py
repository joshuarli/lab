#!/usr/bin/env python3
"""LAB190 single-factor trial; no untrusted execution or host mutation."""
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
ARCHIVE = ROOT.parent/'singularity190-private/receipts.tar.gz'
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

def semantic_gate():
    assert sha(ARCHIVE.read_bytes())=='035167f4d270f6ae707f50fa74debb816c8fb1066293a7ce3aa1e5cee3b53f2b'
    assert sha((BINARY/'xsh').read_bytes())=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
    assert sha((BINARY/'xsht').read_bytes())=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
    assert sha((ROOT/'candidate/numeric.xsh').read_bytes())=='03727217178faf0526527efb6ae017fa27571dc55241a96a1f8ef1058a65c26c'
    assert sha((ROOT/'frozen/prefix-actual.json').read_bytes())=='048d57063fd21f3234f97733887ad2306dc656379c999d530ca0597646faae05'
    for mode in ('baseline','candidate'):
        for script in ('lex_compare.xsh','prefix_compare.xsh'):
            exec_one(f'{mode}-check-{script}',ROOT/mode,[BINARY/'xsht','check','--format','json',script])
    for route in ('default','forced'):
        for case_file in ('lexical-controls','independent-lex'):
            outs=[]
            for mode in ('baseline','candidate'):
                cwd=ROOT/mode
                outs.append(exec_one(f'{case_file}.{mode}.{route}',cwd,[BINARY/'xsh','lex_compare.xsh','--',ROOT/'frozen'/f'{case_file}.json'],route))
            assert outs[0]==outs[1]==gzip.decompress(ref(f'{case_file}.candidate.{route}.stdout.gz')),case_file
            rows=[json.loads(x) for x in outs[0].splitlines()]
            expected=json.loads((ROOT/'frozen'/f'{case_file}.json').read_bytes())
            assert [x['id'] for x in rows]==[x['id'] for x in expected]
            print('exact Lexed',len(rows),route,flush=True)
        outs=[]
        expected=json.loads((ROOT/'frozen/prefix-actual.json').read_bytes())
        for mode in ('baseline','candidate'):
            cwd=ROOT/mode
            outs.append(exec_one(f'prefix-actual.{mode}.{route}',cwd,[BINARY/'xsh','prefix_compare.xsh','--',ROOT/'frozen/prefix-actual.json'],route))
        assert outs[0]==outs[1] and len(outs[0].splitlines())==4784
        rows=[json.loads(x) for x in outs[0].splitlines()]
        assert all(x['id']==c['id'] and x['actual'] is c['want'] for x,c in zip(rows,expected))
        print('exact actual prefix oracle',4784,route,flush=True)

def economics():
    rows=[]
    for c in AWAY:
        prior=[]
        for label in ('B1','B2'):
            d=json.loads(ref(f'{c}.quote.{label}.stats.json'))
            f=json.loads(ref(f'{c}.quote.{label}.profile.json'))
            prior.append(d['execution'])
            assert f['complete'] and f['completeness']['dropped']==f['completeness']['omitted_path_calls']==0
            assert gzip.decompress(ref(f'{c}.quote.{label}.profile.stdout.gz'))==gzip.decompress(ref(f'{c}.quote.{label}.stats.stdout.gz'))
        assert abs(prior[0]['alloc_bytes']-prior[1]['alloc_bytes'])/min(x['alloc_bytes'] for x in prior)<=.02
        new=[]
        for label in ('B1','B2'):
            stats=ROOT/'evidence'/f'{c}.prefix.{label}.stats.json'
            out=exec_one(f'{c}.prefix.{label}.stats',ROOT/'candidate',[BINARY/'xsht','runtime-stats','--json',stats,ROOT/'candidate/measure.xsh','--',ROOT/'frozen'/f'{c}.json','whole'])
            assert out==gzip.decompress(ref(f'{c}.quote.{label}.stats.stdout.gz'))
            d=json.loads(stats.read_bytes())
            assert d['status']==0 and d['tracking_active']
            new.append(d['execution'])
            profile=ROOT/'evidence'/f'{c}.prefix.{label}.profile.json'
            profout=exec_one(f'{c}.prefix.{label}.profile',ROOT/'candidate',[BINARY/'xsht','profile','--json',profile,'--quiet','measure.xsh','--',ROOT/'frozen'/f'{c}.json','whole'])
            assert profout==out
            f=json.loads(profile.read_bytes())
            assert f['complete'] and f['execution_status']==0 and f['completeness']['dropped']==f['completeness']['omitted_path_calls']==0
            idx={i for i,x in enumerate(f['sites']) if x['name']=='prefix_at' and x['file']=='numeric.xsh'}
            children={e['callee'] for e in f['edges'] if e['caller'] in idx}
            assert idx and idx.isdisjoint(children)
            exact=[f['sites'][i] for i in idx if f['sites'][i]['call_site_span']['file']=='lexer.xsh' and f['sites'][i]['call_site_span']['start']==2743]
            assert len(exact)==1
            want_fixed,want_group={'fleet-bytes-cases':(44390,62910),'projection-data32':(42912,54624),'schema143-source35':(64949,83096)}[c]
            assert exact[0]['calls']==want_fixed and sum(f['sites'][i]['calls'] for i in idx)==want_group
            roots=[x for i,x in enumerate(f['sites']) if i not in {e['callee'] for e in f['edges']}]
            print('profile',c,label,'fixed_to_prefix_calls',exact[0]['calls'],'fixed_to_prefix_inclusive',exact[0]['alloc_bytes'],
                  'prefix_all_calls',sum(f['sites'][i]['calls'] for i in idx),'prefix_all_inclusive',sum(f['sites'][i]['alloc_bytes'] for i in idx),
                  'child_bytes',sum(f['sites'][j]['alloc_bytes'] for j in children),'child_names',sorted({f['sites'][j]['name'] for j in children}),
                  'profile_root_bytes',sum(x['alloc_bytes'] for x in roots),flush=True)
        # Conservative paired thresholds: both repeats independently pass vs
        # the smaller old allocation value and smaller old tracked peak.
        alloc=100*(1-max(x['alloc_bytes'] for x in new)/min(x['alloc_bytes'] for x in prior))
        peak=100*(max(x['peak_bytes'] for x in new)/min(x['peak_bytes'] for x in prior)-1)
        row=dict(cohort=c,prior=prior,new=new,alloc_reduction_pct=alloc,peak_increase_pct=peak)
        rows.append(row)
        (ROOT/'evidence/economics.json').write_text(json.dumps(rows,indent=2)+'\n')
        print('economics',row,flush=True)
    ok=all(r['alloc_reduction_pct']>=10 and r['peak_increase_pct']<=5 for r in rows[:2])
    # Secondary semantic-only cohort must not regress tracked allocation
    # by more than 1%; peak separate evidence, not primary promotion gate.
    ok=ok and rows[2]['alloc_reduction_pct']>=-1
    assert ok,('registered materiality/peak gate failed; reject and archive',rows)

def full():
    # Exact existing post-186 treatment stdout is the immutable A arm.
    with (ROOT/'evidence/full-comparison.jsonl').open('w') as record:
        for row in csv.DictReader((ROOT/'evidence/frozen-inputs.tsv').open(),delimiter='\t'):
            file=row['file'];source=ROOT/'frozen'/file
            assert sha(source.read_bytes())==row['sha256']
            out=exec_one(f'{file}.prefix.full',ROOT/'candidate',[BINARY/'xsh','full_compare.xsh','--',source])
            expected=gzip.decompress(ref(f'{file}.quote.full.stdout.gz'))
            same=out==expected
            result=dict(file=file,count=int(row['count']),same=same,sha256=sha(out),summary=out.splitlines()[-1].decode())
            record.write(json.dumps(result,sort_keys=True)+'\n');record.flush()
            assert same,(file,result)
    with (ROOT/'evidence/selected-comparison.jsonl').open('w') as record:
        for c in (*AWAY,'refusal-controls'):
            for route in ('default','forced'):
                out=exec_one(f'{c}.prefix.fuel.{route}',ROOT/'candidate',[BINARY/'xsh','fuel_compare.xsh','--',ROOT/'frozen'/f'{c}.json'],route)
                expected=gzip.decompress(ref(f'{c}.quote.fuel.{route}.stdout.gz'))
                result=dict(cohort=c,route=route,rows=len(out.splitlines()),same=out==expected,sha256=sha(out))
                record.write(json.dumps(result,sort_keys=True)+'\n');record.flush();assert result['same'],result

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
    {'semantic':semantic_gate,'economics':economics,'full':full,'interrupts':interrupts}[sys.argv[1]]()
