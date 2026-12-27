import pathlib as P,gzip,json,collections as C,hashlib,re
from independent_audit import verify
r=P.Path(__file__).resolve().parent.parent/'singularity-tr-stage1-private';e=r/'evidence'
cases={x['id']:x for x in json.load(open(r/'stage1-cases.json'))}
refs=list(map(json.loads,(e/'reference.jsonl').read_text().splitlines()))
print('ref fields',refs[0].keys())
def sha(b):return hashlib.sha256(b).hexdigest()
def read(base):
 p=e/(base+'.stdout.gz');assert (e/(base+'.exit')).read_text().strip()=='0' and not (e/(base+'.stderr')).read_bytes();return gzip.decompress(p.read_bytes())
summary=C.Counter();ops=C.Counter();seen=set(); schemas=[]
for budget in (4096,16384):
 a=read(f'stage1.{budget}.default');b=read(f'stage1.{budget}.forced');assert a==b
 rows=list(map(json.loads,a.splitlines()));assert len(rows)==29 and {x['id'] for x in rows}==set(cases)
 print('budget',budget,'sha256',sha(a))
 for x in rows:
  c=cases[x['id']];p=x['program']
  if not p['admitted']:
   assert not p['functions'] and p['reason'];continue
  expected=c['expected'];actual=json.loads(x['result']);assert type(actual)==type(expected) and actual==expected and x['execution']['ok']
  dig=sha(json.dumps(p,sort_keys=True,separators=(',',':')).encode())
  if dig in seen:continue
  seen.add(dig)
  v=verify(p);assert v['accepted'],(x['id'],v)
  summary['programs']+=1
  for f in v['functions']:
   summary['functions']+=1;summary['pcs']+=len(f['states']);summary['edges']+=f['edges'];summary['init_facts']+=sum(len(s['init']) for s in f['states']);ops.update(f['ops'])
 print('source admitted',sum(x['admitted'] for x in rows))
 if budget==4096:before={x['id']:x for x in rows}
 else:
  for x in rows:
   y=before[x['id']]; assert x['program']==y['program'] and x['result']==y['result'] and x.get('execution')==y.get('execution')
   if x['admitted']:assert 4096-y['fuel']==16384-x['fuel']
print('actual ordinary Programs',dict(summary),dict(ops))
assert len(refs)==58 and len({(x['id'],x['route']) for x in refs})==58
for x in refs:
 c=cases[x['id']];assert c['oracle']==x['oracle']
 if x['oracle']=='success':
  y=json.loads(x['stdout']);assert x['check_rc']==x['rc']==0 and not x['stderr'] and type(y)==type(c['expected']) and y==c['expected']
 elif x['oracle']=='refuse':assert x['check_rc']==2 and 'rc' not in x
 else:assert 'rc' not in x
print('actual product references',dict(C.Counter((x['oracle'],x['check_rc']) for x in refs)))
first=e/'first-treatment'
old= gzip.decompress((first/'accepted-prior.stdout.gz').read_bytes()).splitlines()
new= gzip.decompress((first/'schema135-090.json.composed.historical.stdout.gz').read_bytes()).splitlines()
old_rows={json.loads(l)['id']:l for l in old if l.startswith(b'{')}
new_rows={json.loads(l)['id']:l for l in new if l.startswith(b'{')}
assert len(old_rows)==len(new_rows)==30 and list(old_rows)==list(new_rows)
assert [k for k in old_rows if old_rows[k]!=new_rows[k]]==['scope-nested-type']
assert (first/'schema135-090.json.composed.historical.exit').read_text().strip()=='1' and not (first/'schema135-090.json.composed.historical.stderr').read_bytes()
assert [l for l in new if not l.startswith(b'{')]==[b'wrong admission scope-nested-type',b'cases=30 success=7 runtime=1 budget=0 refusals=11 holds=11 exact_mode_comparisons=24 errors=1']
o=json.load(open(r.parent/'singularity194-private/historical/schema135-090.json'))
n=json.load(open(r/'schema135-090.superseding.json'))
assert len(o)==len(n)==30
a, b = [(x,y) for x,y in zip(o,n) if x!=y][0]
assert sum(x!=y for x,y in zip(o,n))==1 and a['id']=='scope-nested-type' and a['oracle']=='refuse' and b==dict(a,oracle='success')
assert a['reference_status']==0 and a['reference_stdout']=='1\n'
assert json.load(open(r/'scope-extension.json'))==[dict(id=a['id'],source=a['source'],oracle='success',expected=1)]
print('first historical failure exact and one authorized superseding row only')
fa=read('family-census.default');fb=read('family-census.forced');assert fa==fb
fr=list(map(json.loads,fa.splitlines()));assert len(fr)==69 and all(x['program']['reason']=='entry' and not x['program']['functions'] and not x['program']['admitted'] for x in fr)
print('69 full family still refuse entry, both routes')
