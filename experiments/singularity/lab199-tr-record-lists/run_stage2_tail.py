#!/usr/bin/env python3
"""Owned Stage2 Program check-only controls and matched ordinary source interruption."""
from pathlib import Path as P
import json,subprocess as S,time,hashlib,os,sys,gzip
from run_stage2 import R,D,E,B,run,limit,sha,inputs
LAB202=P(os.environ.get('STAGE2_LAB202',R.parent/'singularity202-private'))
def owned():
 cases=json.load(open(R/'owned-stage2-programs.json'));expected={c['id']:c for c in cases};assert len(cases)==29
 run('check-stage2-owned',['check','--format','json','stage1_types.xsh'],checker=True)
 arms=[]
 for route in ('default','forced'):
  out=run(f'owned-stage2.{route}',['stage1_types.xsh','--',R/'owned-stage2-programs.json'],route);arms.append(out);rows=list(map(json.loads,out.splitlines()));assert len(rows)==29
  for c in rows:
   w=expected[c['id']];assert c['verified']==w['verify'] and c['certificate']==w['cert']==c['verified_init'],c
 assert arms[0]==arms[1]
def interruptions():
 for f in ('interrupt_runner.xsh','fleet-bytes-cases.json'):
  assert (D/f).read_bytes()==(LAB202/'candidate'/f).read_bytes()
 run('check-stage2-interrupt',['check','--format','json','interrupt_runner.xsh'],checker=True)
 observed=[]
 for mode,cwd in [('baseline',LAB202/'candidate'),('candidate',D)]:
  for route in ('default','forced'):
   ready=E/f'outer.{mode}.{route}.positive.ready';assert not ready.exists()
   out=run(f'outer.{mode}.{route}.complete',['interrupt_runner.xsh','--','once',ready],route,cwd=cwd);assert ready.read_text()=='ready' and out==b'completed\n'
   ready=E/f'outer.{mode}.{route}.signal.ready';assert not ready.exists();env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
   if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
   # Signal only the owned ordinary finite runner launched here.
   proc=S.Popen(['nice','-n','10',str(B/'xsh'),'interrupt_runner.xsh','--','once',str(ready)],cwd=cwd,env=env,stdout=S.PIPE,stderr=S.PIPE,preexec_fn=limit)
   try:
    deadline=time.monotonic()+20
    while not ready.exists() and proc.poll() is None and time.monotonic()<deadline:time.sleep(.005)
    assert ready.exists() and proc.poll() is None;time.sleep(.02);assert proc.poll() is None
    proc.terminate();stdout,stderr=proc.communicate(timeout=20);row=dict(mode=mode,route=route,status=proc.returncode,stdout=stdout.decode(),stderr=stderr.decode());observed.append(row);print(row,flush=True);assert proc.returncode==3 and not stdout and not stderr
   finally:
    if proc.poll() is None:proc.kill();proc.communicate()
 (E/'interrupts.json').write_text(json.dumps(observed,indent=2)+'\n')
if __name__=='__main__':
 inputs(); {'owned':owned,'interrupts':interruptions}[sys.argv[1]]()
