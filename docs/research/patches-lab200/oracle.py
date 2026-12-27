"""Independent exact finite resolver oracle, not a translation of either authored baseline.
Recursive prefix-tree traversal gives ordered observations; a separate direct
Cartesian feasibility predicate independently checks the selected assignment.
All values fictional, no actual package manager or external actions.
"""
import json,itertools
from pathlib import Path

def out(label,**payload):return {'kind':'outcome','label':label,'payload':payload}
def success(a,b,c):return {'kind':'success','value':{'a':a,'b':b,'c':c}}
def bad(code,pkg='',v=0,target='',lo=0,hi=0):return out('Input.Bad',code=code,pkg=pkg,v=v,target=target,lo=lo,hi=hi)
def allowed_range(lo,hi):return 1<=lo<=hi<=2

def validate(q):
 if not allowed_range(q['rootLo'],q['rootHi']):return bad('root','A',0,'',q['rootLo'],q['rootHi'])
 counts={}
 for e in q['entries']:
  key=e['pkg'],e['v'];counts[key]=counts.get(key,0)+1
 forward={'A':('B','C'),'B':('C',),'C':()}
 for e in q['entries']:
  p,v=e['pkg'],e['v']
  if p not in forward:return bad('package',p,v)
  if v not in (1,2):return bad('version',p,v)
  if counts[p,v]>1:return bad('duplicate',p,v)
  for d in e['deps']:
   if d['target'] not in forward[p]:return bad('edge',p,v,d['target'],d['lo'],d['hi'])
   if not allowed_range(d['lo'],d['hi']):return bad('range',p,v,d['target'],d['lo'],d['hi'])
 return None

def report(result):
 if result['kind']=='success':
  v=result['value'];return dict(kind='ok',label='',words=[],nums=[v['a'],v['b'],v['c']],flags=[])
 p,l=result['payload'],result['label']
 if l=='Input.Bad':return dict(kind='invalid',label=l,words=[p['code'],p['pkg'],p['target']],nums=[p['v'],p['lo'],p['hi']],flags=[])
 kind='unresolved'
 if l=='Reject.Missing':return dict(kind=kind,label=l,words=[p['pkg']],nums=[p['v']],flags=[])
 if l=='Reject.Root':return dict(kind=kind,label=l,words=[],nums=[p['v'],p['lo'],p['hi']],flags=[])
 if l=='Reject.Required':return dict(kind=kind,label=l,words=[p['owner'],p['target']],nums=[p['ownerVersion'],p['lo'],p['hi']],flags=[])
 if l=='Reject.Range':return dict(kind=kind,label=l,words=[p['owner'],p['target']],nums=[p['ownerVersion'],p['v'],p['lo'],p['hi']],flags=[p['optional']])
 raise AssertionError(l)

def wire(id,result,trace):
 r=report(result);fmt=lambda xs:','.join(str(x).lower() if isinstance(x,bool) else str(x) for x in xs)
 return '|'.join([id,r['kind'],r['label'],fmt(r['words']),fmt(r['nums']),fmt(r['flags']),','.join(trace)])

def independent_brute(q,by):
 feasible=[]
 for versions in itertools.product((2,1),(2,1,0),(2,1,0)):
  assignments=dict(zip('ABC',versions))
  if not q['rootLo']<=versions[0]<=q['rootHi']:continue
  if any(v and (p,v) not in by for p,v in assignments.items()):continue
  valid=True
  for p,v in assignments.items():
   if not v:continue
   for d in by[p,v]['deps']:
    t=assignments[d['target']]
    if t==0:valid &= d['optional']
    else:valid &= d['lo']<=t<=d['hi']
  if valid:feasible.append(versions)
 return feasible

def rejected(pkg,v,result):
 p,l=result['payload'],result['label']
 if l=='Reject.Missing': fields=[p['pkg'],p['v']]
 elif l=='Reject.Root': fields=[p['v'],p['lo'],p['hi']]
 elif l=='Reject.Required': fields=[p['owner'],p['ownerVersion'],p['target'],p['lo'],p['hi']]
 elif l=='Reject.Range': fields=[p['owner'],p['ownerVersion'],p['target'],p['v'],p['lo'],p['hi'],str(p['optional']).lower()]
 else:raise AssertionError(l)
 return ':'.join(['reject',pkg,str(v),l]+list(map(str,fields)))

def solve(q):
 invalid=validate(q);trace=[]
 if invalid:return invalid,trace,[]
 by={(e['pkg'],e['v']):e for e in q['entries']}
 def level(depth,chosen):
  pkg='ABC'[depth];first=None
  for v in ((2,1) if depth==0 else (2,1,0)):
   trace.append(f'enter:{pkg}:{v}')
   result=None
   if v and (pkg,v) not in by:result=out('Reject.Missing',pkg=pkg,v=v)
   if result is None and depth==0 and not q['rootLo']<=v<=q['rootHi']:
    result=out('Reject.Root',v=v,lo=q['rootLo'],hi=q['rootHi'])
   if result is None:
    for parent in chosen:
     for d in parent['deps']:
      if d['target']!=pkg:continue
      fields=dict(owner=parent['pkg'],ownerVersion=parent['v'],target=pkg,lo=d['lo'],hi=d['hi'])
      if v==0:
       if d['optional']:trace.append(f"omit:{parent['pkg']}:{parent['v']}:{pkg}")
       else:result=out('Reject.Required',**fields);break
      elif not d['lo']<=v<=d['hi']:
       result=out('Reject.Range',**fields,v=v,optional=d['optional']);break
     if result is not None:break
   if result is None:
    trace.append(f'accept:{pkg}:{v}')
    e=by[pkg,v] if v else dict(pkg=pkg,v=0,deps=[])
    if depth==2:result=success(chosen[0]['v'],chosen[1]['v'],v)
    else:result=level(depth+1,chosen+[e])
   if result['kind']=='outcome':trace.append(f'rollback:{pkg}:{v}')
   trace.append(f'close:{pkg}:{v}')
   if result['kind']=='success':return result
   trace.append(rejected(pkg,v,result))
   if first is None:first=result
  assert first is not None
  return first
 r=level(0,[])
 feasible=independent_brute(q,by)
 if feasible:assert r==success(*feasible[0]),(q['id'],r,feasible)
 else:assert r['kind']=='outcome',q['id']
 return r,trace,[list(x) for x in feasible]

def rendered(x):
 if isinstance(x,bool):return x
 if isinstance(x,int):return str(x)
 if isinstance(x,list):return [rendered(v) for v in x]
 if isinstance(x,dict):return {k:rendered(v) for k,v in x.items()}
 return x
if __name__=='__main__':
 rows=json.loads(Path('fixtures.json').read_text());records=[];wires=[]
 for q in rows:
  r,trace,feasible=solve(q)
  records.append(dict(id=q['id'],result=rendered(r),trace=trace,report=rendered(report(r)),feasible=feasible))
  wires.append(wire(q['id'],r,trace))
 Path('expected.jsonl').write_text(''.join(json.dumps(x,separators=(',',':'))+'\n' for x in records))
 Path('expected.txt').write_text('\n'.join(wires)+'\n')
