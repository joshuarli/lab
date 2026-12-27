#!/usr/bin/env python3
"""Add-only frozen constant boundary controls after pinned product qualification."""
from pathlib import Path as P
import json,os
from run_stage3 import R,identity,run,validate,sha
F=P(os.environ.get('STAGE3_ADDITIONAL',R.parent/'singularity-tr-stage3-additional/frozen/additional.json'))
if __name__=='__main__':
 identity();assert sha(F.read_bytes())=='1a866a5d268c50895dd4d797bbaaec08d410610db58844afac0b6b9bc2d1a5e1';cases=json.load(open(F));assert len(cases)==4
 obs={}
 for budget in (4096,16384):
  for route in ('default','forced'):
   raw=run(f'additional.{budget}.{route}',['stage3_compare.xsh','--',F,budget],route);obs[budget,route]=list(map(json.loads,raw.splitlines()));validate(obs[budget,route],cases)
  assert obs[budget,'default']==obs[budget,'forced']
 for a,b in zip(obs[4096,'default'],obs[16384,'default']):
  assert a['program']==b['program'] and a['result']==b['result'] and a.get('execution')==b.get('execution')
  if a['admitted']:assert 4096-a['fuel']==16384-b['fuel']
 print('add-only mixed literal and lexical immutability boundary exact',flush=True)
