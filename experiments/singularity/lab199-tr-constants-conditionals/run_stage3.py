#!/usr/bin/env python3
"""Bounded ordinary Stage3 source gates; no arbitrary/malformed IR execution."""
from pathlib import Path as P
import json,os,sys,gzip,hashlib,subprocess as S,resource,re
R=P(__file__).resolve().parent;B=P(os.environ.get('STAGE3_PIN_DIR',R.parent/'xsh-release4201fdd5-shared'));D=P(os.environ.get('STAGE3_CANDIDATE',R/'candidate'));E=P(os.environ.get('STAGE3_EVIDENCE',R/'evidence'));W=P(os.environ.get('STAGE3_WITNESS',R.parent/'singularity-tr-stage3-witness/frozen'));sha=lambda b:hashlib.sha256(b).hexdigest()
def limit():resource.setrlimit(resource.RLIMIT_AS,(1536*1024**2,1536*1024**2))
def run(name,args,route='default',checker=False,cwd=None):
 env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
 if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
 p=S.run(['nice','-n','10',str(B/('xsht' if checker else 'xsh')),*map(str,args)],cwd=D if cwd is None else cwd,env=env,capture_output=True,timeout=180,preexec_fn=limit)
 (E/(name+'.stdout.gz')).write_bytes(gzip.compress(p.stdout,mtime=0));(E/(name+'.stderr')).write_bytes(p.stderr);(E/(name+'.exit')).write_text(str(p.returncode)+'\n')
 print(name,p.returncode,len(p.stdout),sha(p.stdout),flush=True)
 if p.returncode!=0:print(p.stderr.decode(errors='replace')[:5000],flush=True)
 assert p.returncode==0,(name,p.returncode)
 if checker:assert not p.stdout and re.fullmatch(rb'xsht check: [^\n]+\n',p.stderr),(name,p.stdout,p.stderr)
 else:assert not p.stderr,(name,p.stderr)
 return p.stdout

def typed(a,b):
 if type(a) is not type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys() and all(typed(v,b[k]) for k,v in a.items())
 if isinstance(a,list):return len(a)==len(b) and all(typed(x,y) for x,y in zip(a,b))
 return a==b

def identity():
 for n,h in [('xsh','67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'),('xsht','07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9')]:assert sha((B/n).read_bytes())==h
 for n,h in [('family.json','aaa7e13288a2ee687a87d5de058d13fe62bfbd5c7918422b9602f513aeb940d2'),('stage3-controlled.json','eafd02a7d49dfbf2ae7c57b6685416ae624e0266becd091c94eb6a560e62778e'),('stage3-model-dispositions.json','5f82861183bdb24448aaa8843d6c1b5d9b94c56304c3fc1ef37663a1024e0c8a')]:assert sha((W/n).read_bytes())==h
 orig=json.load(open(W/'stage3-controlled.json'));disp=json.load(open(W/'stage3-model-dispositions.json')); model=json.load(open(R/'controlled-model.json'));assert len(orig)==len(model)==28 and all(b==dict(a,oracle=disp[a['id']]) for a,b in zip(orig,model))
 for line in (R/'candidate-source-manifest.tsv').read_text().splitlines():
  name,blob,digest=line.split('\t');assert sha((D/name).read_bytes())==digest,name

def check():
 for f in ('schemas','parser','function_parser','control_parser','pipeline','stage3_compare','family_census'):
  run('check-'+f,['check','--format','json',f+'.xsh'],checker=True)

def validate(rows,cases):
 expected={c['id']:c for c in cases};assert len(rows)==len(expected)
 gaps=[]
 for row in rows:
  c=expected[row['id']]; want=c['oracle']
  if want=='success':
   if not row['admitted'] or not row.get('execution',{}).get('ok'):
    gaps.append((c['id'],row['reason'],row['result']));continue
   assert typed(json.loads(row['result']),c['expected']),(c['id'],row['result'],c['expected'])
  elif want=='runtime':
   if not row['admitted'] or row.get('execution',{}).get('ok') is not False or row['result']!='division-by-zero':gaps.append((c['id'],row['reason'],row['result']))
  else:
   if row['admitted'] or row['program']['functions']:gaps.append((c['id'],'unexpected-admission',row['result']))
 if gaps:print('GAPS',json.dumps(gaps,ensure_ascii=False),flush=True)
 assert not gaps,'Stage3 source gap(s)'

def stage(smoke=False):
 identity();check();groups=[('controlled',R/'controlled-model.json'),('tr-full-family',W/'family.json')]
 for label,f in groups:
  cases=json.load(open(f));obs={}
  for budget in ((4096,) if smoke else (4096,16384)):
   for route in (('default',) if smoke else ('default','forced')):
    raw=run(f'{label}.{budget}.{route}',['stage3_compare.xsh','--',f,budget],route);obs[budget,route]=list(map(json.loads,raw.splitlines()));validate(obs[budget,route],cases)
  if not smoke:
   assert obs[4096,'default']==obs[4096,'forced'] and obs[16384,'default']==obs[16384,'forced']
   for a,b in zip(obs[4096,'default'],obs[16384,'default']):
    assert a['program']==b['program'] and a['result']==b['result'] and a.get('execution')==b.get('execution')
    if a['admitted']:assert 4096-a['fuel']==16384-b['fuel'],a['id']

def census():
 allowed={'record-constant','typed-tail-if-else-if','actual-compare-alone','actual-subtract-alone'};changed=[]
 for group in ('features','supplemental','family'):
  f=W/(group+'.json');both={}
  for route in ('default','forced'):
   for mode in ('baseline','candidate'):
    raw=run(f'census.{group}.{mode}.{route}',['family_census.xsh','--',f],route,cwd=R/'baseline' if mode=='baseline' else D);both[mode,route]=list(map(json.loads,raw.splitlines()))
  assert both['baseline','default']==both['baseline','forced'] and both['candidate','default']==both['candidate','forced']
  if group=='family':
   old=P(os.environ.get('STAGE3_STAGE2', R.parent/'singularity-tr-stage2-private'))/'combined-evidence'
   for route in ('default','forced'):
    assert gzip.decompress((E/f'census.family.baseline.{route}.stdout.gz').read_bytes())==gzip.decompress((old/f'family-census.{route}.stdout.gz').read_bytes())
  full=[json.loads(x) for x in gzip.decompress((E/'tr-full-family.4096.default.stdout.gz').read_bytes()).splitlines()] if group=='family' else []
  for i,(a,b) in enumerate(zip(both['baseline','default'],both['candidate','default'])):
   assert a['id']==b['id'];x,y=a['program'],b['program']
   if group=='family':assert not x['admitted'] and y['admitted'] and b['id']==full[i]['id'] and y==full[i]['program'];continue
   if a['id'] in allowed:assert not x['admitted'] and y['admitted'];changed.append(a['id']);continue
   assert x['admitted']==y['admitted'],(group,a['id'],'unexpected admission change')
   if x['admitted']:assert x==y,(group,a['id'],'prior admitted Program changed')
   elif x!=y:
    assert a['id']=='constant-field-wrong' and not x['admitted'] and not y['admitted'] and not x['functions'] and not y['functions'] and y['reason']=='unknown-field',(group,a['id'],x['reason'],y['reason'])
    print('named approved malformed diagnostic only',group,a['id'],x['reason'],y['reason'],flush=True)
 assert set(changed)==allowed,changed
 print('original LAB199 census admitted Programs preserved; four named scope positives + 69 unchanged family now admitted',flush=True)
if __name__=='__main__':
 identity();action=sys.argv[1]
 if action=='check':check()
 elif action=='smoke':stage(True)
 elif action=='stage':stage()
 elif action=='census':census()
 else:raise SystemExit('mode')
