#!/usr/bin/env python3
"""Run preregistered current-source pair with exact pinned release, isolated dirs."""
from pathlib import Path
import hashlib
import json
import os
import random
import resource
import shutil
import subprocess
import sys
import time

root, source, binary = map(Path, sys.argv[1:4])
phase = sys.argv[4]
here = Path(__file__).resolve().parent
release = 'b29303014216eda9e3ec3625f37d1b89d9003c34'
source_rev = 'da7241273b4f8fc5f8f86f0f6dad70dd20646851'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(binary/'xsh') == '4c98d578490d755316c8922bc7d582004b96dd26af490d204b3b36361b0b016f'
assert sha(binary/'xsht') == '8083ce60ddf32bf51e7036a4b2a30a996f99e1eebede9d4e1d82bdfced582fa7'
assert subprocess.check_output(['git','-C',source,'rev-parse','HEAD'],text=True).strip() == source_rev
names = [f'src/{name}.ts' for name in ['constants','index','internal','restoreAll','spy','spyOn','utils']]
command = ['src/xts.xsh','transpile','tests/external/tinyspy','scratch-output',*names]
trees = {arm: root/arm for arm in ('A','B','W')}
receipt = root/'receipt'
receipt.mkdir(exist_ok=True,parents=True)

def run(arm, name, args, profile=False):
    cwd = trees[arm]
    out = receipt/name
    out.mkdir()
    dest = cwd/'scratch-output'
    if dest.exists(): shutil.rmtree(dest)
    env = os.environ.copy()
    for k in ['XSH_INTERNAL_TEST_FORCE_FRAMES','XSH_PREPARED_CACHE','XSH_PROFILE']:
        env.pop(k,None)
    env.update(HOME=str(cwd/'home'),TMPDIR=str(cwd/'tmp'),XDG_CACHE_HOME=str(cwd/'cache'),XSH_MODULE_PATH=str(cwd),PATH=f'{binary}:{env["PATH"]}')
    timing_start = resource.getrusage(resource.RUSAGE_CHILDREN)
    wall_start = time.monotonic_ns()
    cmd = [str(binary/'xsh'),*args]
    if profile: cmd = [str(binary/'xsht'),'profile','--json',str(out/'profile.json'),'--quiet',*args]
    proc = subprocess.run(cmd,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
    wall = (time.monotonic_ns()-wall_start)/1e9
    timing_end = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = timing_end.ru_utime + timing_end.ru_stime - timing_start.ru_utime - timing_start.ru_stime
    (out/'stdout').write_bytes(proc.stdout); (out/'stderr').write_bytes(proc.stderr)
    outputs = {str(p.relative_to(dest)): sha(p) for p in sorted(dest.rglob('*')) if p.is_file()}
    summary = dict(arm=arm,rc=proc.returncode,stdout=sha(out/'stdout'),stderr=sha(out/'stderr'),outputs=outputs,cpu=cpu,wall=wall,load=os.getloadavg(),command=cmd)
    (out/'summary.json').write_text(json.dumps(summary,sort_keys=True)+'\n')
    print(name,summary['rc'], round(cpu,3),len(outputs),flush=True)
    return summary

def parity(a,b):
    for k in ['rc','stdout','stderr','outputs']:
        assert a[k]==b[k],(k,a[k],b[k])
    assert a['rc']==0,a

def setup(arm):
    cwd=trees[arm]
    cwd.mkdir()
    archive=subprocess.Popen(['git','-C',source,'archive',source_rev],stdout=subprocess.PIPE)
    subprocess.run(['tar','xf','-','-C',cwd],stdin=archive.stdout,check=True)
    archive.stdout.close(); assert archive.wait()==0
    for name in ['home','tmp','cache']: (cwd/name).mkdir()
    shutil.copyfile(here/'diagnostics.xsh',cwd/'lab37-diagnostics.xsh')
    subprocess.run(['sha256sum','-c',here/'tinyspy-inputs.sha256'],cwd=cwd,check=True)

if phase=='setup':
    setup('A'); setup('W')
    subprocess.run([sys.executable,here/'rewrite.py',trees['W'],'witness'],check=True)
elif phase=='activate':
    activation={}
    for workload,args in [('transpile',command),('diagnostics',['lab37-diagnostics.xsh'])]:
        base=run('A','activation-'+workload+'-A',args)
        name='activation-'+workload+'-W'
        witness=run('W',name,args,True); parity(base,witness)
        d=json.loads((receipt/name/'profile.json').read_text()); assert d['complete'] and d['execution_status']==0
        counts={kind:sum(x['calls'] for x in d['sites'] if x['name']=='lab37_'+kind and x['kind']=='pure' and x['file'].endswith('/src/parser/parser.xsh')) for kind in ['singleton','leading','multiple','pending_expect']}
        print('activation',workload,counts,flush=True)
        activation[workload]=counts
        assert counts['singleton']>0
        if workload=='diagnostics': assert all(counts.values()),counts
    (receipt/'activation.json').write_text(json.dumps(activation,sort_keys=True,indent=2)+'\n')
    c=activation['transpile']; assert c['singleton']>=300 and c['singleton']/sum(c.values())>=.4, c
elif phase=='candidate-setup':
    c=json.loads((receipt/'activation.json').read_text())['transpile']; assert c['singleton']>=300 and c['singleton']/sum(c.values())>=.4,c
    setup('B'); subprocess.run([sys.executable,here/'rewrite.py',trees['B'],'candidate'],check=True)
elif phase in ('correctness','correctness-retry'):
    for name,args in [('parser',['tests/parser.xsh']),('forms',['tests/forms.xsh']),('operators',['tests/operators.xsh']),('diagnostics',['lab37-diagnostics.xsh']),('transpile',command)]:
        if phase=='correctness-retry' and name in ('parser','forms','operators'): continue
        if phase=='correctness-retry': name+='-retry'
        a=run('A',name+'-A',args);b=run('B',name+'-B',args);parity(a,b)
        if name.startswith('transpile'): assert len(a['outputs'])==7
elif phase=='profile':
    for workload,args in [('transpile',command),('diagnostics',['lab37-diagnostics.xsh'])]:
        rows=[]
        for i,arm in enumerate(('A','B','B','A')):
            name=f'profile-{workload}-{i}-{arm}'
            row=run(arm,name,args,True)
            assert row['rc']==0
            d=json.loads((receipt/name/'profile.json').read_text()); assert d['complete'] and d['execution_status']==0
            sites={}
            for target in ('union_or_intersection','transpile','parse_one','parse'):
                selected=[s for s in d['sites'] if s['name']==target and s['kind'] in ('pure','proc')]
                # Inclusive allocations; target functions are named and only called from same modules.
                sites[target]=dict(calls=sum(s['calls'] for s in selected),alloc_count=sum(s['alloc_count'] for s in selected),alloc_bytes=sum(s['alloc_bytes'] for s in selected),n=len(selected),files=sorted(set(s['file'].replace(str(trees[arm]),'') for s in selected)))
            assert sites['union_or_intersection']['calls']>0,sites
            row['sites']=sites;rows.append(row)
            (out:=receipt/name/'summary.json').write_text(json.dumps(row,sort_keys=True)+'\n')
        for row in rows[1:]: parity(rows[0],row)
        (receipt/f'profile-{workload}.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')
elif phase=='timing':
    rng=random.Random(16)
    schedule=[('AA',i,['A','A']) for i in range(6)]+[('AB',i,['A','B']) for i in range(6)]
    rng.shuffle(schedule)
    rows=[]
    for kind,i,arms in schedule:
        rng.shuffle(arms)
        pair=[run(arm,f'timing-{kind}-{i}-{j}-{arm}',command) for j,arm in enumerate(arms)]
        parity(*pair)
        rows.append(dict(kind=kind,index=i,first=pair[0],second=pair[1]))
    (receipt/'timing.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')
else: raise ValueError(phase)
