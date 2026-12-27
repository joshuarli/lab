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
ARCHIVE = ROOT.parent/'singularity186-private/handoff/receipts.tar.gz'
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
    assert sha(ARCHIVE.read_bytes())=='8ef0cd730760829f0b261363380ff0d324f3ab4524ea7e4d8f093a1dbb850aba'
    assert sha((BINARY/'xsh').read_bytes())=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
    assert sha((BINARY/'xsht').read_bytes())=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
    assert sha((ROOT/'candidate/lexer.xsh').read_bytes())=='ffd0c0cdeddbd9e81f3592b7921c8632ad13edee5868e9268074f8eff7bfa413'
    out=exec_one('finite-model', ROOT/'frozen',['python3','finite_oracle.py'])
    assert b"'finite_byte_class_cases': 819, 'mismatch': 0" in out
    for mode in ('baseline','candidate'):
        exec_one(f'{mode}-check-lex',ROOT/mode,[BINARY/'xsht','check','--format','json','lex_compare.xsh'])
        exec_one(f'{mode}-check-finite-actual',ROOT/f'test-only-{mode}',[BINARY/'xsht','check','--format','json','quote_compare.xsh'])
    for route in ('default','forced'):
        for case_file in ('lexical-controls','independent-lex'):
            outs=[]
            for mode in ('baseline','candidate'):
                cwd=ROOT/mode
                outs.append(exec_one(f'{case_file}.{mode}.{route}',cwd,[BINARY/'xsh','lex_compare.xsh','--',ROOT/'frozen'/f'{case_file}.json'],route))
            assert outs[0]==outs[1],case_file
            rows=[json.loads(x) for x in outs[0].splitlines()]
            expected=json.loads((ROOT/'frozen'/f'{case_file}.json').read_bytes())
            assert [x['id'] for x in rows]==[x['id'] for x in expected]
            if case_file=='independent-lex':
                for x,c in zip(rows,expected):
                    d=x['lexed']
                    assert d['admitted'] is c['admitted'] and d['reason']==c['reason'],(x,c)
                    if c['id']=='plain-earlier-branch':
                        assert [(t['start'],t['end'],t['lexeme']) for t in d['tokens']]==[(0,3,'"a"'),(3,3,'')],x
                    if c['id']=='nonascii-comment':
                        assert [t['tag'] for t in d['tokens']]==[14,15,53] and [(t['start'],t['end']) for t in d['tokens']]==[(0,11),(11,12),(12,12)],x
                    if not c['admitted']:
                        assert d['refused_at']==c['offset'] and not d['tokens'],(x,c)
            print('exact Lexed',len(rows),route,flush=True)
        outs=[]
        for mode in ('baseline','candidate'):
            cwd=ROOT/f'test-only-{mode}'
            outs.append(exec_one(f'finite-actual.{mode}.{route}',cwd,[BINARY/'xsh','quote_compare.xsh','--',ROOT/'frozen/finite-actual.json'],route))
        assert outs[0]==outs[1] and len(outs[0].splitlines())==1638
        print('exact actual predicate offsets',1638,route,flush=True)

def economics():
    rows=[]
    for c in AWAY:
        prior=[]
        for label in ('B1','B2'):
            d=json.loads(ref(f'{c}.whole.{label}.json'))
            f=json.loads(ref(f'{c}.{label}.profile.json'))
            prior.append(d['execution'])
            assert f['complete'] and f['completeness']['dropped']==f['completeness']['omitted_path_calls']==0
            assert ref(f'{c}.{label}.profile.stdout')==ref(f'{c}.whole.{label}.stdout')
        assert abs(prior[0]['alloc_bytes']-prior[1]['alloc_bytes'])/min(x['alloc_bytes'] for x in prior)<=.02
        new=[]
        for label in ('B1','B2'):
            stats=ROOT/'evidence'/f'{c}.quote.{label}.stats.json'
            out=exec_one(f'{c}.quote.{label}.stats',ROOT/'candidate',[BINARY/'xsht','runtime-stats','--json',stats,ROOT/'candidate/measure.xsh','--',ROOT/'frozen'/f'{c}.json','whole'])
            assert out==ref(f'{c}.whole.{label}.stdout')
            d=json.loads(stats.read_bytes())
            assert d['status']==0 and d['tracking_active']
            new.append(d['execution'])
            profile=ROOT/'evidence'/f'{c}.quote.{label}.profile.json'
            profout=exec_one(f'{c}.quote.{label}.profile',ROOT/'candidate',[BINARY/'xsht','profile','--json',profile,'--quiet','measure.xsh','--',ROOT/'frozen'/f'{c}.json','whole'])
            assert profout==out
            f=json.loads(profile.read_bytes())
            assert f['complete'] and f['execution_status']==0 and f['completeness']['dropped']==f['completeness']['omitted_path_calls']==0
            q=[(i,x) for i,x in enumerate(f['sites']) if x['name']=='quote_at' and x['file']=='lexer.xsh']
            assert len(q)==1
            index,site=q[0]
            edges=[e for e in f['edges'] if e['callee']==index]
            assert len(edges)==1 and f['sites'][edges[0]['caller']]['name']=='lex_flat' and edges[0]['calls']==site['calls']
            roots=[x for i,x in enumerate(f['sites']) if i not in {e['callee'] for e in f['edges']}]
            print('profile',c,label,'quote_calls',site['calls'],'quote_inclusive_bytes',site['alloc_bytes'],'profile_root_bytes',sum(x['alloc_bytes'] for x in roots),flush=True)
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
            out=exec_one(f'{file}.quote.full',ROOT/'candidate',[BINARY/'xsh','full_compare.xsh','--',source])
            expected=gzip.decompress(ref(f'{file}.candidate.stdout.gz'))
            same=out==expected
            result=dict(file=file,count=int(row['count']),same=same,sha256=sha(out),summary=out.splitlines()[-1].decode())
            record.write(json.dumps(result,sort_keys=True)+'\n');record.flush()
            assert same,(file,result)
    with (ROOT/'evidence/selected-comparison.jsonl').open('w') as record:
        for c in (*AWAY,'refusal-controls'):
            for route in ('default','forced'):
                out=exec_one(f'{c}.quote.fuel.{route}',ROOT/'candidate',[BINARY/'xsh','fuel_compare.xsh','--',ROOT/'frozen'/f'{c}.json'],route)
                expected=gzip.decompress(ref(f'{c}.candidate.{route}.stdout.gz'))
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
