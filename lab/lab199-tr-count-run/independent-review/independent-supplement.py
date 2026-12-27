from pathlib import Path
import hashlib,json,sys,collections,re
root=Path(sys.argv[1]); f=root/'frozen'; e=root/'evidence'
def verify_manifest(path,base):
 for row in path.read_text().splitlines():
  h,name=row.split(maxsplit=1); assert hashlib.sha256((base/name).read_bytes()).hexdigest()==h,(path,name)
verify_manifest(f/'INPUTS.sha256',f)
verify_manifest(f/'SUPPLEMENTAL.sha256',f)
verify_manifest(e/'baseline-sha256.txt',root/'baseline')
# Original raw receipts unchanged since first independent audit.
prior={'family-reference':'905fe3851644dda9dae6eb409a0b089ddb1cb26d4d21f3774cbb5a62740ab5a2','features-reference':'3d6729e8b262514c20ee60dd2e5624f0f239989fe1e5d4431a7a434505e0ae55','family-model-default':'9490a9497c02e651bac0a5013ab9a02051cf16baad6460af5683c91ea1c99a90','family-model-forced':'9490a9497c02e651bac0a5013ab9a02051cf16baad6460af5683c91ea1c99a90','features-model-default':'d2ff46d0ccda2d85cabb7e76a52e2616b90a5010a6039702afa8eb8dbdea1fdd','features-model-forced':'d2ff46d0ccda2d85cabb7e76a52e2616b90a5010a6039702afa8eb8dbdea1fdd'}
for k,h in prior.items(): assert hashlib.sha256((e/(k+'.jsonl')).read_bytes()).hexdigest()==h,k
assert (e/'landed-blobs.tsv').read_bytes()==(e/'baseline-blobs.tsv').read_bytes()
def typed(a,b):
 if type(a) is not type(b): return False
 if type(a) is dict: return a.keys()==b.keys() and all(typed(a[k],b[k]) for k in a)
 if type(a) is list: return len(a)==len(b) and all(typed(x,y) for x,y in zip(a,b))
 return a==b
items=json.loads((f/'supplemental.json').read_text())
assert len(items)==15
# Independent manual expected record and literal results, calculated from the
# isolated source bodies. This is not a general interpreter.
expected={'flat-contextual-read':3+4,'typed-local-annotation-alone':3,'unannotated-local-control':3,'flat-contextual-structural-eq':(3,4)==(3,4),'flat-contextual-structural-neq':(3,4)==(3,5),'same-shape-contextual-assign':4,'nested-read-only':4,'list-flat-record-only':4,'list-frame-known-int':[3,4][0],'negative-index-known-int':[3,4][-1],'empty-index-known-int':None,'list-iteration-known-int':sum([1,2,3]),'actual-compare-alone':0,'actual-subtract-alone':dict(zip(('major','minor'),divmod(10**9-1,10**9))),'actual-add-positive-control':dict(zip(('major','minor'),divmod(2*(3*10**9+4),10**9)))}
source=(f/'tr-source.xsh').read_text().splitlines(keepends=True)
for i,item in enumerate(items):
 assert typed(item['expected'],expected[item['id']])
 assert (root/'cases'/f'supplemental-{i:03d}.xsh').read_text()==item['source']
 if item['id'].startswith('actual-'):
  name=item['id'].split('-')[1]
  start,=[i for i,l in enumerate(source) if l.startswith('pure '+name+'(')]
  stop=next(i for i in range(start+1,len(source)) if source[i]=='}\n')
  assert ''.join(source[start:stop+1]) in item['source']
refs=[json.loads(x) for x in (e/'supplemental-reference.jsonl').read_text().splitlines()]
assert len(refs)==30 and len({(r['id'],r['route']) for r in refs})==30
for row in refs:
 assert row['check_rc']==0 and not row['check_stdout']
 if row['oracle']=='success':
  assert row['rc']==0 and not row['stderr']
  assert typed(json.loads(row['stdout']),expected[row['id']])
 else:
  assert row['id']=='empty-index-known-int' and row['oracle']=='runtime' and row['rc']==3 and not row['stdout'] and 'index-out-of-range' in row['stderr']
raw=(e/'supplemental-model-default.jsonl').read_bytes()
assert raw==(e/'supplemental-model-forced.jsonl').read_bytes()
assert all(not (e/f'supplemental-model-{mode}.stderr').read_bytes() for mode in ('default','forced'))
model=[json.loads(x) for x in raw.splitlines()]
assert [r['id'] for r in model]==[i['id'] for i in items]
reasons={}
admitted=[]
for row in model:
 id=row['id']
 if row['admitted']:
  assert row['checked'] and row['count']>0 and not row['reason']
  if id=='empty-index-known-int': assert row['result']=='not-executed'
  else:
   assert typed(json.loads(row['result']),expected[id])
   admitted.append(id)
 else:
  assert row['checked'] is False and row['count']==0 and row['reason'] and not row['result']
  reasons[id]=row['reason']
assert len(admitted)==7 and len(reasons)==7
print('prior6 raw receipts unchanged; supplemental15 exact source files, 3 exact donor definitions')
print('product typed success28, runtime2; model7 exact successful +1 not executed +7 refusals, routes byte identical')
print('admitted',admitted)
print('refusals',reasons)
