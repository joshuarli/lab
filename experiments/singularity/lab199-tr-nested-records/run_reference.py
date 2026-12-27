#!/usr/bin/env python3
"""Pinned product checking and ordinary positive reference execution only."""
from pathlib import Path as P
import json,subprocess as S,resource,os,hashlib
r=P(__file__).resolve().parent; pins=P(os.environ.get('STAGE1_PIN_DIR',r.parent/'xsh-release4201fdd5-shared')); cs=json.load(open(r/'stage1-cases.json'))
for n,h in [('xsh','67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'),('xsht','07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9')]:assert hashlib.sha256((pins/n).read_bytes()).hexdigest()==h
def limit():resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
with open(r/'evidence/reference.jsonl','w') as o:
 for i,c in enumerate(cs):
  src=r/'cases'/f'{i:03}.xsh';src.write_text(c['source'])
  for route in ('default','forced'):
   env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
   if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
   p=S.run([str(pins/'xsht'),'check',str(src)],env=env,capture_output=True,text=True,timeout=15,preexec_fn=limit)
   rec=dict(id=c['id'],route=route,oracle=c['oracle'],check_rc=p.returncode,check_stdout=p.stdout,check_stderr=p.stderr,expected=c['expected'])
   if p.returncode==0 and c['oracle']=='success':
    p=S.run([str(pins/'xsh'),str(src)],env=env,capture_output=True,text=True,timeout=15,preexec_fn=limit);rec.update(rc=p.returncode,stdout=p.stdout,stderr=p.stderr)
   o.write(json.dumps(rec,ensure_ascii=False)+'\n');o.flush()
   print(c['id'],route,rec['check_rc'],rec.get('rc'),rec.get('stdout','').strip(),flush=True)
   if c['oracle']=='success':
    assert rec['check_rc']==0 and rec['rc']==0 and not rec['stderr'] and json.loads(rec['stdout'])==c['expected'] and type(json.loads(rec['stdout'])) is type(c['expected'])
   elif c['oracle']=='refuse':assert rec['check_rc']==2 and 'rc' not in rec
   else:assert 'rc' not in rec
for route in ('default','forced'):
 env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
 if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
 with open(r/'evidence'/f'baseline-{route}.jsonl','w') as o,open(r/'evidence'/f'baseline-{route}.stderr','w') as e:
  p=S.run([str(pins/'xsh'),str(r/'baseline/census.xsh'),str(r/'stage1-cases.json')],env=env,stdout=o,stderr=e,timeout=120,preexec_fn=limit);assert p.returncode==0;print('BASELINE',route,p.returncode)
