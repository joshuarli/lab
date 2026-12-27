#!/usr/bin/env python3
"""Exact LAB52 parse-only baseline gate, isolated candidate and qualification."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess as sp
import sys

root, source_tar, archive, binary = map(Path,sys.argv[1:5]); phase=sys.argv[5]
here=Path(__file__).resolve().parent
shared=here.parent/'phase5_elf_header'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source_tar)=='8855121130d7e90d33e2e5202b2b39554164a0f1883d3d65c819c10478ad906d'
assert archive.stat().st_size==6880890 and sha(archive)=='a0e0870039c61cde91053276a3debf48380d7e8c3c075984f07236cb812e85de'
assert sha(binary/'xsh')=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
assert sha(binary/'xsht')=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
manifest=[line.split('\t') for line in (shared/'object.manifest.tsv').read_text().splitlines()]
assert len(manifest)==64 and len({x[0] for x in manifest})==64
receipt=root/'receipt';receipt.mkdir(parents=True,exist_ok=True)
objects=root/'objects'; inputs=[str(objects/n) for n,_,_ in manifest]
base_stdout='6ec142d71ec7f890e30799671da758ba767af207accbc6a17cdba1a57b9863fd'
empty=hashlib.sha256(b'').hexdigest()

def setup(arm):
    d=root/arm; d.mkdir()
    sp.run(['tar','xzf',source_tar,'--strip-components=1','-C',d],check=True)
    assert sha(d/'src/elf/object.xsh')=='f313ae9ea154a63a94c5dac4b145e74d8417287cb46769f99833a04a5b7f9a3c'
    assert sha(d/'src/elf/names.xsh')=='4905fbe7e623798d14287756bc309193f921638b3b917e0f0962b15ff25d8cc1'
    assert sha(d/'tests/elf/names_test.xsh')=='ed690edbb6a62a4341424d852d335634c9519a401551d19b3353baac1b05c2f5'
    assert sha(d/'src/elf/fields.xsh')=='7ef1bf72db00ecb14a367baf34a56b9175a380803b153fea8642379ff7c2f635'
    for name in ['home','tmp','cache']: (d/name).mkdir()
    shutil.copyfile(shared/'census.xsh',d/'lab52-census.xsh')
    shutil.copyfile(here/'name-controls.xsh',d/'lab52-name-controls.xsh')
    return d

def run(arm,name,args,tool='xsh',route='default',census=False):
    d=root/arm; out=receipt/name;out.mkdir()
    env=os.environ.copy();env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
    env.update(HOME=str(d/'home'),TMPDIR=str(d/'tmp'),XDG_CACHE_HOME=str(d/'cache'),XSH_PREPARED_CACHE='off',XSH_MODULE_PATH=str(d),PATH=f'{binary}:{env["PATH"]}')
    if route=='forced': env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    extra=[]; exe='xsh'
    if tool=='profile': exe='xsht';extra=['profile','--json',str(out/'profile.json'),'--quiet']
    elif tool=='stats': exe='xsht';extra=['runtime-stats','--json',str(out/'stats.json')]
    elif tool=='test': exe='xsht';extra=['test','-j','2','--exact-ids-file',str(shared/'ids.json'),'--events-jsonl',str(out/'events.jsonl')]
    cmd=['nice','-n','10',str(binary/exe),*extra,*args]
    p=sp.run(cmd,cwd=d,env=env,capture_output=True,timeout=180)
    (out/'stdout').write_bytes(p.stdout);(out/'stderr').write_bytes(p.stderr)
    row=dict(name=name,arm=arm,tool=tool,route=route,rc=p.returncode,stdout=sha(out/'stdout'),stderr=sha(out/'stderr'),command=cmd)
    (out/'summary.json').write_text(json.dumps(row,sort_keys=True)+'\n')
    print(name,p.returncode,flush=True)
    assert p.returncode==0,row
    if census: assert row['stdout']==base_stdout and row['stderr']==empty,row
    return row

def profile_sites(name, cohort=True):
    out=receipt/name; p=json.loads((out/'profile.json').read_text()); assert p['complete'] and p['execution_status']==0
    sites={}
    for target in ['parse','decode','decode_escaped','has_lookalike','sequence_length','mark']:
        ss=[s for s in p['sites'] if s['name']==target and s['kind']=='pure' and s['file'].endswith('/src/elf/'+('object.xsh' if target=='parse' else 'names.xsh'))]
        sites[target]={k:sum(s[k] for s in ss) for k in ['calls','alloc_count','alloc_bytes']};sites[target]['sites']=ss
    if cohort:
        assert sites['parse']['calls']==64 and sites['decode']['calls']==25648 and sites['decode_escaped']['calls']==0
        assert sites['sequence_length']['calls']==0 and sites['mark']['calls']==0
    else:
        assert sites['decode']['calls']==28,sites['decode']
        assert sites['decode_escaped']['calls']==(21 if name.endswith('-B') else 0),sites['decode_escaped']
        assert sites['sequence_length']['calls']>0 and sites['mark']['calls']>0
    (out/'sites.json').write_text(json.dumps(sites,sort_keys=True,indent=2)+'\n')
    print('profile sites',[(t,sites[t]['calls'],sites[t]['alloc_count'],sites[t]['alloc_bytes']) for t in ('parse','decode','decode_escaped')],flush=True)
    return sites

def gate():
    s=json.loads((receipt/'baseline-profile/sites.json').read_text()); p=s['parse']; h=s['decode']
    assert p['calls']==64 and h['calls']==25648 and s['decode_escaped']['calls']==0 and s['sequence_length']['calls']==0
    fractions={k:h[k]/p[k] for k in ('alloc_count','alloc_bytes')}
    print('baseline target fractions',fractions,flush=True)
    assert max(fractions.values())>=.05, fractions

if phase=='baseline':
    actual=sp.check_output(['ar','t',archive]); assert actual==(shared/'archive.members').read_bytes(); assert actual.decode().splitlines()[2:]==[x[0] for x in manifest]
    objects.mkdir()
    for n,size,hash_ in manifest:
        data=sp.check_output(['ar','p',archive,n]); assert len(data)==int(size) and hashlib.sha256(data).hexdigest()==hash_
        (objects/n).write_bytes(data)
    setup('A'); run('A','baseline-profile',['lab52-census.xsh','--',*inputs],tool='profile',census=True);profile_sites('baseline-profile'); gate()
elif phase=='candidate':
    gate(); b=setup('B'); sp.run([sys.executable,here/'rewrite.py',b],check=True)
    assert sha(b/'src/elf/object.xsh')=='f313ae9ea154a63a94c5dac4b145e74d8417287cb46769f99833a04a5b7f9a3c'
    c=setup('C')
    for arm,label in [('A','old'),('B','fast')]:
        shutil.copyfile(root/arm/'src/elf/names.xsh',c/'src/elf'/f'lab52_{label}_names.xsh')
        raw=(root/arm/'src/elf/object.xsh').read_bytes(); assert raw.count(b'use src.elf.names\n')==1
        (c/'src/elf'/f'lab52_{label}_reader.xsh').write_bytes(raw.replace(b'use src.elf.names\n',f'use src.elf.lab52_{label}_names as names\n'.encode()))
    shutil.copyfile(here/'full-equality.xsh',c/'lab52-full-equality.xsh')
elif phase=='correctness':
    for mode in ('default','forced'):
        for arm in ('A','B'):
            run(arm,f'census-{arm}-{mode}',['lab52-census.xsh','--',*inputs],route=mode,census=True)
            run(arm,f'names-{arm}-{mode}',['lab52-name-controls.xsh'],route=mode)
        for filename in ['stdout','stderr']:
            assert (receipt/f'names-A-{mode}'/filename).read_bytes()==(receipt/f'names-B-{mode}'/filename).read_bytes()
        assert (receipt/f'names-A-{mode}/stderr').read_bytes()==b''
        assert len((receipt/f'names-A-{mode}/stdout').read_text().splitlines())==21
        run('C',f'equality-{mode}',['lab52-full-equality.xsh','--',*inputs],route=mode)
    for filename in ['stdout','stderr']:
        assert (receipt/'equality-default'/filename).read_bytes()==(receipt/'equality-forced'/filename).read_bytes()
        assert (receipt/'names-A-default'/filename).read_bytes()==(receipt/'names-A-forced'/filename).read_bytes()
    assert (receipt/'equality-default/stderr').read_bytes()==b''
    lines=(receipt/'equality-default/stdout').read_text().splitlines()
    assert lines[2:-1]==[x[0] for x in manifest] and lines[-1]=='64 exact complete typed Object results'
    for arm in ('A','B'):
        name=f'names-profile-{arm}';run(arm,name,['lab52-name-controls.xsh'],tool='profile'); profile_sites(name,cohort=False)
        assert (receipt/name/'stdout').read_bytes()==(receipt/f'names-A-default/stdout').read_bytes()
        assert (receipt/name/'stderr').read_bytes()==b''
elif phase=='stats':
    for i,arm in enumerate(('A','B','B','A')):
        name=f'stats-{i}-{arm}'; run(arm,name,['lab52-census.xsh','--',*inputs],tool='stats',census=True)
        s=json.loads((receipt/name/'stats.json').read_text()); assert s['tracking_active'] and s['status']==0
        print(name,s['execution'],flush=True)
    for i,arm in enumerate(('A','B','B','A')):
        name=f'profile-{i}-{arm}'; run(arm,name,['lab52-census.xsh','--',*inputs],tool='profile',census=True); profile_sites(name)
elif phase=='tests':
    for mode in ('default','forced'):
        name=f'elf-reloc-emit-B-{mode}'; run('B',name,[],tool='test',route=mode)
        events=[json.loads(x) for x in (receipt/name/'events.jsonl').read_text().splitlines()]
        ids=json.loads((shared/'ids.json').read_text()); assert events[0]['selected']==ids and len(ids)==225
        end=events[-1]; assert end['status']==0 and end['selected']==225 and end['completed']==225 and end['counts']['passed']==225 and all(v==0 for k,v in end['counts'].items() if k!='passed')
        cases=[x for x in events if x['event']=='case_finished']; assert len(cases)==225 and {x['case_id'] for x in cases}==set(ids) and all(x['outcome']=='passed' and x['reason'] is None for x in cases)
else: raise ValueError(phase)
