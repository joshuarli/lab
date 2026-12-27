#!/usr/bin/env python3
"""Read-only raw receipt verification; no workload or malformed IR execution."""
from pathlib import Path as P
import json,gzip,hashlib,re,collections,csv,sys
R=P(sys.argv[1]).resolve();A=P(sys.argv[2]).resolve();L=P(sys.argv[3]).resolve();E=R/'combined-evidence';sha=lambda b:hashlib.sha256(b).hexdigest()
def raw(d,n):return gzip.decompress((d/(n+'.stdout.gz')).read_bytes())
def observed(n):
 assert (E/(n+'.exit')).read_text()=='0\n' and not (E/(n+'.stderr')).read_bytes(),n
 return raw(E,n)
source=json.load(open(A/'source-cases.json'));model=json.load(open(A/'model-cases.json'));assert len(source)==len(model)==53
pairs=[(a,b) for a,b in zip(source,model) if a!=b];assert len(pairs)==1 and pairs[0][0]['id']=='list-max-row16' and pairs[0][1]==dict(pairs[0][0],oracle='scope-hold')
byid={c['id']:c for c in model};arms={};olds={}
for budget in (4096,16384):
 for route in ('default','forced'):
  key=budget,route;arms[key]=list(map(json.loads,observed(f'stage2.{budget}.{route}').splitlines()));olds[key]=list(map(json.loads,observed(f'baseline-full.{budget}.{route}').splitlines()));assert len(arms[key])==len(olds[key])==53
  for c in arms[key]:
   w=byid[c['id']]
   if w['oracle']=='success':v=json.loads(c['result']);assert c['admitted'] and c['execution']['ok'] and type(v) is type(w['expected']) and v==w['expected']
   elif w['oracle']=='runtime':assert c['admitted'] and not c['execution']['ok'] and c['result']=='index-out-of-range'
   else:assert not c['admitted'] and not c['program']['functions']
 for a,b in zip(olds[budget,'default'],arms[budget,'default']):
  if a['admitted']:assert a==b
 assert arms[budget,'default']==arms[budget,'forced'] and olds[budget,'default']==olds[budget,'forced']
for a,b in zip(arms[4096,'default'],arms[16384,'default']):
 assert a['program']==b['program'] and a['result']==b['result'] and a.get('execution')==b.get('execution')
 if a['admitted']:assert 4096-a['fuel']==16384-b['fuel']
assert observed('stage2.4096.default')==raw(E,'initial-smoke')
assert sum(c['admitted'] for c in olds[4096,'default'])==4
assert sum(c['admitted'] for c in arms[4096,'default'])==39
owned= {x['id']:x for x in json.loads(gzip.decompress((A/'owned-stage2-programs.json.gz').read_bytes()))}
for route in ('default','forced'):
 rows=list(map(json.loads,observed('owned-stage2.'+route).splitlines()));assert len(rows)==len(owned)==29
 for c in rows:w=owned[c['id']];assert c['verified']==w['verify'] and c['certificate']==w['cert']==c['verified_init']
# Preserve every accepted Stage1 raw historical and bounded source receipt.
expected=L/'expected';historical=list(csv.DictReader((L/'historical-cases.tsv').open(),delimiter='\t'));assert len(historical)==35
counts={};total=collections.Counter()
for route in ('default','forced'):
 sums=collections.Counter()
 for x in historical:
  n=x['file']+'.composed.historical';out=observed(n+'.'+route);assert out==raw(expected,n),n
  sums.update({k:int(v) for k,v in re.findall(r'([a-z_]+)=(\d+)',out.splitlines()[-1].decode())})
 assert sums==dict(cases=1567,success=1302,runtime=189,budget=2,refusals=63,holds=11,exact_mode_comparisons=4479,errors=0),sums
 counts[route]=dict(sums);total+=sums
prior=[]
for n in ['stage1','scope-extension']:
 for budget in (4096,16384):
  for route in ('default','forced'):prior.append(f'{n}.{budget}.{route}')
for route in ('default','forced'):
 for n in ['family-census','owned-program-controls','legacy-nested-schema-control']:prior.append(f'{n}.{route}')
 for n in ['lexical-controls','independent-lex','prefix-actual']:prior.append(f'{n}.{route}.composition')
 for n in ['fuel_controls.xsh','type_controls.xsh']:prior.append(f'{n}.{route}.composition')
for n in ('full-family-cases','extension-controls','preregistered-cases','feature-cases','additional-controls-final'):
 for budget in (4096,16384):
  for route in ('default','forced'):prior.append(f'{n}.{budget}.{route}.composition')
for n in prior:assert observed(n)==raw(expected,n),n
assert len(prior)==44
lab202=[]
for route in ('default','forced'):
 for n,size in [('direct-lex',498),('direct-prefix',669)]:
  key=f'{n}.candidate.{route}';out=observed(key);assert len(out.splitlines())==size and out==raw(L/'evidence',key);lab202.append(key)
 key=f'fixed.probe-candidate.{route}';out=observed(key);assert len(out.splitlines())==4402 and out==raw(L/'evidence',key);lab202.append(key)
 for n in ('fleet-bytes-cases','projection-data32','schema143-source35','refusal-controls'):
  key=f'{n}.candidate.fuel.{route}';assert observed(key)==raw(L/'evidence',key);lab202.append(key)
assert len(lab202)==14
interrupt=json.load(open(E/'interrupts.json'));assert len(interrupt)==4 and {(x['mode'],x['route']) for x in interrupt}=={(m,r) for m in ('baseline','candidate') for r in ('default','forced')}
for x in interrupt:
 assert x['status']==3 and x['stdout']==x['stderr']==''
 n=f"outer.{x['mode']}.{x['route']}.complete";assert observed(n)==b'completed\n'
print(json.dumps(dict(stage2_source_rows=53,stage2_source_arms=212,admitted=39,ordinary_success=37,runtime_faults=2,malformed_and_scope_refusals=14,old_admitted_exact=4,owned_controls=29,prior_historical_routes=counts,prior_other_exact=len(prior),lab202_exact=len(lab202),owned_interruptions=len(interrupt),historical_total=dict(total)),sort_keys=True))
