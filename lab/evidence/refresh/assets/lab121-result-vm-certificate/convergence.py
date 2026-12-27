import copy,hashlib,json,pathlib,subprocess,sys
from collections import Counter
from audit import verify,js,write,sha
P=pathlib.Path
PIN='8892e62ec2af4f80d213d6d4bc2787b43641d829'
ROOT='lab/singularity/convergence/'
DIGESTS={'pipeline.xsh':'9a192a7d4ea6fe6458d296689338be7f6af5cc8771503a8e6f8b5599936544e2','export_certificates.xsh':'7fc84645eb7db561a3759d3268fac6a392d363670543e27db8b2947b8f82cb2e','ci116-cases.json':'dc36063e8b0dbb778833232f028d57f631f27e86557e09eccbfd7acbe81e4903'}
def get(path,expected):
 b=path.read_bytes();assert sha(b)==expected,(path,sha(b));return b
def normalized(p,v):
 p=copy.deepcopy(p)
 if v=='89-control':
  for fn in p['functions']:
   for i in fn['code']:assert 'data' not in i;i['data']=[]
 return p
def check(p,c,expected):
 if not isinstance(c,dict) or set(c)!={'functions'}:return 'certificate shape'
 fs=c['functions']
 if not isinstance(fs,list) or len(fs)!=len(expected):return 'function count'
 for fi,(rows,fn) in enumerate(zip(fs,expected)):
  if not isinstance(rows,list) or len(rows)!=len(fn['states']):return f'PC count {fi}'
  slots=p['functions'][fi]['slots']
  for pc,(row,st) in enumerate(zip(rows,fn['states'])):
   if not isinstance(row,dict) or set(row)!={'reached','initialized'} or row['reached'] is not True:return f'reach or row shape {fi}:{pc}'
   b=row['initialized']
   if not isinstance(b,list) or len(b)!=slots or not all(type(x) is bool for x in b):return f'slot vector {fi}:{pc}'
   if [i for i,x in enumerate(b) if x]!=st['init']:return f'init fact mismatch {fi}:{pc}'
 return None
def main():
 repo=P(sys.argv[1]); old=P(sys.argv[2]); manifest=P(sys.argv[3]); actual=P(sys.argv[4]); out=P(sys.argv[5])
 source={}
 for n,h in DIGESTS.items():
  b=subprocess.check_output(['git','-C',str(repo),'show',PIN+':'+ROOT+n]);assert sha(b)==h
  source[n]=b
 assert sha(actual.read_bytes())=='1730f0877ee199cc57f7b8a11515047b5caa5ec7d281b54b8537956f2b702159'
 rows=[json.loads(l) for l in actual.read_bytes().splitlines()]
 prior=json.loads(get(old,'b6f24487f97f2062c739e01580263ef2c418992ccc6db70321071fb0c4292c9a'))
 frozen=json.loads(get(manifest,'77c9b1e978757b294d94c3a15ff941d46464512a8053d1e9dcae58b7067cb821'))
 original={v+'/'+c['id']:(v,c) for v,x in prior.items() for c in x['cases']}
 original_fixtures={v+'/'+c['id']:c for v,x in frozen.items() for c in x['cases']}
 actual_fixtures=json.loads(source['ci116-cases.json'])
 assert len(actual_fixtures)==len(original)==35 and {f['id'] for f in actual_fixtures}==set(original)
 for f in actual_fixtures:
  oldf=original_fixtures[f['id']]
  assert sha(f['source'].encode())==oldf['sha256']
  assert f['oracle']=={'success':'success','runtime':'runtime','budget':'budget','static-refuse':'refuse','scope-refuse':'refuse'}[oldf['kind']]
 assert len(rows)==35 and {r['id'] for r in rows}==set(original)
 result=[];target=None
 for row in rows:
  v,prev=original[row['id']];p=row['program'];c=row['certificate'];assert p==normalized(prev['program'],v),(row['id'],'unexpected IR difference')
  if not p['admitted']:
   assert c is None and not p['functions'];result.append({'id':row['id'],'refused':p['reason']});continue
  ans=verify(p,'103-collections');assert ans['accepted'],(row['id'],ans)
  why=check(p,c,ans['functions']);assert why is None,(row['id'],why)
  # Compare the independently derived states against historical LAB116 cert too.
  assert ans['functions']==[{**f,'checked_exits':{}} for f in prev['audit']['functions']],(row['id'],'derived state drift')
  fs=ans['functions']
  result.append({'id':row['id'],'functions':len(fs),'pcs':sum(len(f['states']) for f in fs),'edges':sum(f['edges'] for f in fs),'backedges':sum(f['backedges'] for f in fs),'program_digest':sha(js(p)),'certificate_digest':sha(js(c)),'all_states_equal':True})
  if target is None and p['functions'][0]['slots']>0 and len(c['functions'][0])>1:target=(row['id'],p,c,fs)
 assert target
 id,p,c,fs=target
 def mutate(name,change):
  bad=copy.deepcopy(c);change(bad);why=check(p,bad,fs);assert why is not None,name
  return {'id':name,'target':id,'rejected':why}
 mutants=[
  mutate('invent-or-erase-init',lambda a:a['functions'][0][0]['initialized'].__setitem__(0,not a['functions'][0][0]['initialized'][0])),
  mutate('unreached-row',lambda a:a['functions'][0][0].__setitem__('reached',False)),
  mutate('truncated-slot-vector',lambda a:a['functions'][0][0]['initialized'].pop()),
  mutate('missing-pc',lambda a:a['functions'][0].pop()),
  mutate('missing-function',lambda a:a['functions'].pop()),
  mutate('non-bool-slot',lambda a:a['functions'][0][0]['initialized'].__setitem__(0,1)),
 ]
 write(out,{'source_sha256':DIGESTS,'source_commit':PIN,'export_sha256':sha(actual.read_bytes()),'results':result,'check_only_mutants':mutants})
 print({'admitted':sum('pcs' in r for r in result),'refused':sum('refused' in r for r in result),'functions':sum(r.get('functions',0) for r in result),'pcs':sum(r.get('pcs',0) for r in result),'edges':sum(r.get('edges',0) for r in result),'backedges':sum(r.get('backedges',0) for r in result),'mutants':len(mutants)})
if __name__=='__main__':main()
