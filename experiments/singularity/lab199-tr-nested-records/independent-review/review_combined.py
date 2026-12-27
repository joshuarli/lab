import pathlib as P,gzip,json,collections as C,hashlib,re,csv
from independent_audit import verify
r=P.Path(__file__).resolve().parent.parent/'singularity-tr-stage1-private';e=r/'combined-evidence';old=r.parent/'singularity198-private/composition'
def sha(b):return hashlib.sha256(b).hexdigest()
def raw(p):return gzip.decompress(p.read_bytes())
def read(base):
 p=e/(base+'.stdout.gz');assert (e/(base+'.exit')).read_text().strip()=='0' and not (e/(base+'.stderr')).read_bytes();return raw(p)
for line in (r/'combined-source-manifest.tsv').read_text().splitlines():
 n,git,h=line.split('\t');b=(r/'combined'/n).read_bytes();assert sha(b)==h and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==git
 if n=='lexer.xsh':assert b==(r.parent/'singularity201-private/candidate'/n).read_bytes()
 else:assert b==(r/'candidate'/n).read_bytes()
print('exact combined manifest and source composition')
for budget in (4096,16384):
 for route in ('default','forced'):
  name=f'stage1.{budget}.{route}'
  assert read(name)==raw(r/'evidence'/(name+'.stdout.gz'))
  name=f'scope-extension.{budget}.{route}'
  z=json.loads(read(name));assert z['id']=='scope-nested-type' and z['admitted'] and z['result']=='1' and z['execution']['ok'] and z['execution']['value']['kind']=='Int' and z['execution']['value']['integer']==1 and z['fuel']==budget-2
  v=verify(z['program']);assert v['accepted']
  if budget==4096 and route=='default':scope=z['program']
  else:assert z['program']==scope
refs=[json.loads(x) for x in (e/'scope-reference.jsonl').read_text().splitlines()]
assert len(refs)==2 and {x['route'] for x in refs}=={'default','forced'}
for x in refs:assert x['id']=='scope-nested-type' and x['check_rc']==x['rc']==0 and x['stdout']=='1\n' and not x['stderr']
for route in ('default','forced'):
 name=f'family-census.{route}';assert read(name)==raw(r/'evidence'/(name+'.stdout.gz'))
 name=f'lab201-fixed.{route}'; y=read(name)
 assert y==raw(r.parent/'singularity201-private/evidence'/f'probe-candidate.{route}.fixed.stdout.gz') and len(y.splitlines())==4402 and sha(y)=='b97c4cb2e46fec3517a2afb4f4cbf3618f0ac573c33341183d807ce651151d1a'
print('combined source arms exact, scope product and model all budgets/routes exact with 2 PCs, family69 still held, LAB201 fixed 4402 x2 exact')
stats=C.Counter()
for f in csv.DictReader((old/'historical-cases.tsv').open(),delimiter='\t'):
 name=f['file'];src=old/'historical'/name;assert sha(src.read_bytes())==f['sha256']
 label=name+'.composed.historical'
 if not (e/(label+'.exit')).exists():continue
 out=read(label);want=raw(old/'evidence'/(label+'.stdout.gz'))
 if name=='schema135-090.json':
  a=want.splitlines();b=out.splitlines();assert len(a)==len(b)==31
  diff=[(i,x,y) for i,(x,y) in enumerate(zip(a[:-1],b[:-1])) if x!=y];assert len(diff)==1
  _,aa,bb=diff[0];u,v=map(json.loads,(aa,bb));assert u['id']==v['id']=='scope-nested-type' and not u['program']['admitted'] and u['program']['reason']=='record-fields' and v['program']==scope
  assert a[-1]==b'cases=30 success=7 runtime=1 budget=0 refusals=11 holds=11 exact_mode_comparisons=24 errors=0' and b[-1]==b'cases=30 success=8 runtime=1 budget=0 refusals=10 holds=11 exact_mode_comparisons=27 errors=0'
 else:assert out==want,name
 stats.update({k:int(v) for k,v in re.findall(rb'(\w+)=(\d+)',out.splitlines()[-1])})
 stats['batches']+=1
print('historical actual combined',stats)
labels=[f'{n}.{route}.composition' for route in ('default','forced') for n in ('lexical-controls','independent-lex','prefix-actual','fuel_controls.xsh','type_controls.xsh')]
labels += [f'{n}.{budget}.{route}.composition' for n in ('full-family-cases','extension-controls','preregistered-cases','feature-cases','additional-controls-final') for budget in (4096,16384) for route in ('default','forced')]
complete=[]
for label in labels:
 if not (e/(label+'.exit')).exists():continue
 assert read(label)==raw(old/'evidence'/(label+'.stdout.gz')),label
 complete.append(label)
print('prior named exact arms',len(complete),'of',len(labels))
