"""Interpret the frozen V6 raw row witnesses without importing the evaluator."""
from pathlib import Path
from itertools import product
import json
raw=[json.loads(x) for x in Path('raw.jsonl').read_text().splitlines()]
assert len(raw)==2397 and all(r['pass'] and r['actual']==r['expected'] for r in raw)
sig=next(r['actual']['signatures'] for r in raw if r['kind']=='genericStatic')
universe=['E.A','E.B','E.C','E.R','E.S']
subsets=[{l for i,l in enumerate(universe) if m>>i&1} for m in range(32)]
def row_eval(row,mapping):
 out=set(row['labels'])
 for tail in row['tails']:
  out |= mapping[tail['variable']]-set(tail['except'])
 for c in row.get('conditions',[]):
  if any(all(a['label'] in mapping[a['variable']] for a in term) for term in c['terms']):
   out.add(c['label'])
 return out
cases=0
for name in ['dispatch','collected','forwarded']:
 s=sig[name]
 params=[json.loads(x.split('!',1)[1]) for x in s['params'][:2]]
 vars=[a['tails'][0]['variable'] for a in params]
 assert all(a['labels']==[] and a['tails'][0]['except']==[] for a in params)
 if name=='collected':
  assert s['row']=={'labels':[],'tails':[]}
  row=json.loads(s['result'].split('!',1)[1][:-1])
 else: row=s['row']
 for f,g in product(subsets,repeat=2):
  expected=f-{'E.A','E.B'} | (g if f&{'E.A','E.B'} else set())
  assert row_eval(row,dict(zip(vars,(f,g))))==expected,(name,f,g,row)
  cases+=1
print('independent symbolic interpretation',cases,'all assignments = 3 × 32 × 32')
closed=0
for r in raw:
 if r['kind']!='generic': continue
 case=json.loads(r['name'].split(' ',1)[1]); f,g,n,mode=[case[k] for k in ('f','g','n','mode')]
 row=set()
 if f&4: row.add('E.C')
 if f&3:
  if g&1: row.add('E.R')
  if g&2: row.add('E.S')
 trace=['f']
 if n==3 and f&4: result={'kind':'outcome','label':'E.C','payload':'73'}
 elif n in (1,2) and f&(1<<(n-1)):
  label=['E.A','E.B'][n-1]; payload=['alpha','beta'][n-1]; trace+=['route:'+label,'g:'+label]
  if n==1 and g&1:result={'kind':'outcome','label':'E.R','payload':label+':'+payload}
  elif n==2 and g&2:result={'kind':'outcome','label':'E.S','payload':'89'}
  else:result={'kind':'success','value':label+':'+payload}
 else:result={'kind':'success','value':'ordinary'}
 if mode=='collected':result={'kind':'success','value':{'kind':'captured','result':result}};row=set()
 expected={'ok':True,'result':result,'row':{'labels':sorted(row),'tails':[]},'trace':trace}
 assert r['actual']==expected,r['name']
 closed+=1
print('independent closed generic raw interpretations',closed)
