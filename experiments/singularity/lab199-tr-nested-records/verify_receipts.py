#!/usr/bin/env python3
"""Verify raw source/typed result observations and the only authorized scope delta; no execution."""
from pathlib import Path as P
import sys,json,gzip,hashlib,re,collections
R=P(sys.argv[1]).resolve(); OLD=P(sys.argv[2]).resolve(); F=P(sys.argv[3]).resolve() if len(sys.argv)>3 else R
I=R/'evidence'; C=R/'combined-evidence'; sha=lambda b:hashlib.sha256(b).hexdigest()
def raw(d,n):return gzip.decompress((d/(n+'.stdout.gz')).read_bytes())
def checked(n):
 assert (C/(n+'.exit')).read_text()=='0\n' and not (C/(n+'.stderr')).read_bytes(),n
 return raw(C,n)
# Product reference classifications plus actual typed values (never run holds).
cases={c['id']:c for c in json.load(open(F/'stage1-cases.json'))}; refs=[json.loads(x) for x in (I/'reference.jsonl').read_text().splitlines()]; assert len(refs)==58
for ref in refs:
 c=cases[ref['id']]; assert ref['route'] in ('default','forced') and ref['expected']==c['expected']
 if c['oracle']=='success':
  value=json.loads(ref['stdout']);assert ref['check_rc']==ref['rc']==0 and value==c['expected'] and type(value) is type(c['expected']) and not ref['stderr']
 elif c['oracle']=='refuse':assert ref['check_rc']==2 and 'rc' not in ref
 else:assert 'rc' not in ref
assert (I/'baseline-default.jsonl').read_bytes()==(I/'baseline-forced.jsonl').read_bytes()
assert all(not c['admitted'] and c['count']==0 for c in map(json.loads,(I/'baseline-default.jsonl').read_text().splitlines()))
for budget in (4096,16384):
 for route in ('default','forced'):
  name=f'stage1.{budget}.{route}'; out=checked(name); assert out==raw(I,name)
  rows=list(map(json.loads,out.splitlines())); assert len(rows)==29
  for row in rows:
   c=cases[row['id']]
   if c['oracle']=='success':
    v=json.loads(row['result']);assert row['admitted'] and row['execution']['ok'] and type(v) is type(c['expected']) and v==c['expected']
   else: assert not row['admitted'] and not row['program']['functions']
for route in ('default','forced'):
 name='family-census.'+route; assert checked(name)==raw(I,name)
 assert len(checked(name).splitlines())==69 and all(not r['program']['admitted'] and not r['program']['functions'] and r['program']['reason']=='entry' for r in map(json.loads,checked(name).splitlines()))
for name,file in [('owned-program-controls','owned-program-controls.json'),('legacy-nested-schema-control','legacy-nested-schema-control.json')]:
 oracle={c['id']:c for c in json.load(open(F/file))}
 for route in ('default','forced'):
  got=list(map(json.loads,checked(name+'.'+route).splitlines()));assert len(got)==len(oracle)
  for c in got: exp=oracle[c['id']];assert c['verified']==exp['verify'] and c['certificate']==exp['cert']==c['verified_init']
refs=list(map(json.loads,(C/'scope-reference.jsonl').read_text().splitlines()));assert len(refs)==2 and all(r['check_rc']==r['rc']==0 and r['stdout']=='1\n' and not r['stderr'] for r in refs)
rows={}
for budget in (4096,16384):
 for route in ('default','forced'):
  row=json.loads(checked(f'scope-extension.{budget}.{route}'));assert row['admitted'] and row['execution']['ok'] and row['result']=='1';rows[budget,route]=row
assert rows[4096,'default']==rows[4096,'forced'] and rows[16384,'default']==rows[16384,'forced']
a,b=rows[4096,'default'],rows[16384,'default'];assert a['program']==b['program'] and a['execution']==b['execution'] and 4096-a['fuel']==16384-b['fuel']
for route in ('default','forced'):
 out=checked('lab201-fixed.'+route);assert len(out.splitlines())==4402 and sha(out)=='b97c4cb2e46fec3517a2afb4f4cbf3618f0ac573c33341183d807ce651151d1a'
# Prior accepted LAB198 exact per-process stdout (input manifests and hashes are pinned in its artifact).
sums=collections.Counter();n=0;exact=0;differences=[]
for p in sorted(OLD.glob('*.composed.historical.stdout.gz')):
 name=p.name[:-len('.stdout.gz')];out=checked(name);want=gzip.decompress(p.read_bytes());n+=1
 if name.startswith('schema135-090.json.'):
  aa=want.splitlines();bb=out.splitlines();assert len(aa)==len(bb)==31
  for x,y in zip(aa[:-1],bb[:-1]):
   if x==y:exact+=1;continue
   x,y=map(json.loads,(x,y));assert x['id']==y['id']=='scope-nested-type' and x['program']['reason']=='record-fields' and not x['program']['admitted'] and y['program']==a['program'];differences.append(x['id'])
 else:
  assert out==want,name;exact+=len(out.splitlines())-1
 summary=out.splitlines()[-1].decode();sums.update({k:int(v) for k,v in re.findall(r'([a-z_]+)=(\d+)',summary)})
assert n==35 and exact==1566 and differences==['scope-nested-type'];assert sums==dict(cases=1567,success=1302,runtime=189,budget=2,refusals=63,holds=11,exact_mode_comparisons=4479,errors=0),sums
other=[]
for p in sorted(OLD.glob('*.composition.stdout.gz')):
 name=p.name[:-len('.stdout.gz')];assert checked(name)==gzip.decompress(p.read_bytes()),name;other.append(name)
assert len(other)==30,len(other) # six lexical/direct + four fuel/type + twenty family
print(json.dumps(dict(historical_chunks=n,unchanged_rows=exact,authorized_new_positive=differences,summary=dict(sums),explicit_default_equalities=(sums['success']+sums['runtime']+sums['budget'])*4,prior_other_exact=len(other),stage1_arms=116,scope_arms=4,owned_controls=42,lab201_direct_rows=8804),sort_keys=True))
