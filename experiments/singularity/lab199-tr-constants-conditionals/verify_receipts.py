#!/usr/bin/env python3
"""Read-only independent-of-runtime raw receipt verification for Stage3."""
from pathlib import Path as P
import json,gzip,hashlib,csv,collections,re,sys
R=P(sys.argv[1]).resolve();A=P(sys.argv[2]).resolve();S2=P(sys.argv[3]).resolve();W=P(sys.argv[4]).resolve();OLD=P(sys.argv[5]).resolve();E=R/'evidence';O=S2/'combined-evidence';sha=lambda b:hashlib.sha256(b).hexdigest()
def raw(d,n):return gzip.decompress((d/(n+'.stdout.gz')).read_bytes())
def observed(n):
 assert (E/(n+'.exit')).read_text()=='0\n' and not (E/(n+'.stderr')).read_bytes(),n
 return raw(E,n)
def typed(a,b):
 if type(a) is not type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys() and all(typed(v,b[k]) for k,v in a.items())
 if isinstance(a,list):return len(a)==len(b) and all(typed(x,y) for x,y in zip(a,b))
 return a==b
def arms(label,cases,runtime='division-by-zero'):
 expected={c['id']:c for c in cases};rows={}
 for budget in (4096,16384):
  for route in ('default','forced'):
   key=budget,route;rows[key]=list(map(json.loads,observed(f'{label}.{budget}.{route}').splitlines()));assert len(rows[key])==len(cases)
   for c in rows[key]:
    w=expected[c['id']]
    if w['oracle']=='success':assert c['admitted'] and c['execution']['ok'] and typed(json.loads(c['result']),w['expected'])
    elif w['oracle']=='runtime':assert c['admitted'] and not c['execution']['ok'] and c['result']==runtime
    else:assert not c['admitted'] and not c['program']['functions']
  assert rows[budget,'default']==rows[budget,'forced']
 for a,b in zip(rows[4096,'default'],rows[16384,'default']):
  assert a['program']==b['program'] and a['result']==b['result'] and a.get('execution')==b.get('execution')
  if a['admitted']:assert 4096-a['fuel']==16384-b['fuel']
 return rows[4096,'default']
orig=json.load(open(W/'stage3-controlled.json'));disp=json.load(open(W/'stage3-model-dispositions.json'));model=json.load(open(A/'controlled-model.json'));assert len(orig)==len(model)==28 and all(b==dict(a,oracle=disp[a['id']]) for a,b in zip(orig,model))
control=arms('controlled',model); family=arms('tr-full-family',json.load(open(W/'family.json')));assert len(control)==28 and len(family)==69
assert observed('controlled.4096.default')==raw(E,'initial-controlled') and observed('tr-full-family.4096.default')==raw(E,'initial-tr-full-family')
assert sum(c['admitted'] for c in control)==13 and all(c['admitted'] and c['execution']['ok'] for c in family)
assert max(4096-c['fuel'] for c in family)==1168
# Compare original selection census, allowing only root's four approved positives and one deeper malformed diagnostic.
changed=[];diagnostic=[]
for group in ('features','supplemental','family'):
 both={}
 for route in ('default','forced'):
  for mode in ('baseline','candidate'):both[mode,route]=list(map(json.loads,observed(f'census.{group}.{mode}.{route}').splitlines()))
 assert both['baseline','default']==both['baseline','forced'] and both['candidate','default']==both['candidate','forced']
 if group=='family':
  for route in ('default','forced'):assert observed(f'census.family.baseline.{route}')==raw(O,f'family-census.{route}')
 for i,(a,b) in enumerate(zip(both['baseline','default'],both['candidate','default'])):
  x,y=a['program'],b['program'];assert a['id']==b['id']
  if group=='family':assert not x['admitted'] and y['admitted'] and y==family[i]['program'];continue
  if x!=y:
   if a['id']=='constant-field-wrong':assert not x['admitted'] and not y['admitted'] and not x['functions'] and not y['functions'] and x['reason']=='entry' and y['reason']=='unknown-field';diagnostic.append(a['id'])
   else:assert not x['admitted'] and y['admitted'];changed.append(a['id'])
assert sorted(changed)==sorted(['record-constant','typed-tail-if-else-if','actual-compare-alone','actual-subtract-alone']) and diagnostic==['constant-field-wrong']
owned={c['id']:c for c in json.loads(gzip.decompress((A/'owned-stage3-programs.json.gz').read_bytes()))}
for route in ('default','forced'):
 rows=list(map(json.loads,observed('owned-stage3.'+route).splitlines()));assert len(rows)==len(owned)==23
 for c in rows:w=owned[c['id']];assert c['verified']==w['verify'] and c['certificate']==w['cert']==c['verified_init']
prior=[]
for budget in (4096,16384):
 for route in ('default','forced'):
  for label in ('stage2','stage1','scope-extension'):prior.append(f'{label}.{budget}.{route}')
for route in ('default','forced'):
 for label in ('owned-stage2','owned-program-controls','legacy-nested-schema-control'):prior.append(f'{label}.{route}')
 for label in ('lexical-controls','independent-lex','prefix-actual'):prior.append(f'{label}.{route}.composition')
 for label in ('fuel_controls.xsh','type_controls.xsh'):prior.append(f'{label}.{route}.composition')
 for label in ('direct-lex.candidate','direct-prefix.candidate','fixed.probe-candidate'):prior.append(f'{label}.{route}')
 for label in ('fleet-bytes-cases','projection-data32','schema143-source35','refusal-controls'):prior.append(f'{label}.candidate.fuel.{route}')
for label in ('full-family-cases','extension-controls','preregistered-cases','feature-cases','additional-controls-final'):
 for budget in (4096,16384):
  for route in ('default','forced'):prior.append(f'{label}.{budget}.{route}.composition')
assert len(prior)==62
for k in prior:assert observed(k)==raw(O,k),k
historical=list(csv.DictReader((OLD/'historical-cases.tsv').open(),delimiter='\t'));assert len(historical)==35
hc={}
for route in ('default','forced'):
 sums=collections.Counter()
 for x in historical:
  key=x['file']+'.composed.historical.'+route;out=observed(key);assert out==raw(O,key);sums.update({k:int(v) for k,v in re.findall(r'([a-z_]+)=(\d+)',out.splitlines()[-1].decode())})
 assert sums==dict(cases=1567,success=1302,runtime=189,budget=2,refusals=63,holds=11,exact_mode_comparisons=4479,errors=0);hc[route]=dict(sums)
interrupt=json.load(open(E/'interrupts.json'));assert len(interrupt)==4 and {(x['mode'],x['route']) for x in interrupt}=={(m,r) for m in ('baseline','candidate') for r in ('default','forced')}
for x in interrupt:assert x['status']==3 and x['stdout']==x['stderr']=='' and observed(f"outer.{x['mode']}.{x['route']}.complete")==b'completed\n'
summary=dict(controlled_source_rows=28,ordinary_success=12,ordinary_runtime=1,held_or_malformed=15,tr_family_rows=69,tr_family_default_exact=69,tr_family_elevated_exact=69,tr_max_logical_pcs=1168,source_observations=388,named_scope_positives=sorted(changed),named_malformed_diagnostic=diagnostic,owned_controls=23,prior_raw_other=len(prior),historical_routes=hc,owned_interruptions=4)
if (A/'additional.json').exists():
 extra=arms('additional',json.load(open(A/'additional.json')));assert len(extra)==4;summary['addonly_rows']=len(extra);summary['addonly_observations']=16
print(json.dumps(summary,sort_keys=True))
