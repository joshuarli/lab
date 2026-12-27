#!/usr/bin/env python3
"""Bounded Stage2 source qualification; never execute malformed or held Programs."""
from pathlib import Path as P
import json,subprocess as S,resource,os,sys,gzip,hashlib,re
R=P(__file__).resolve().parent;B=P(os.environ.get('STAGE2_PIN_DIR',R.parent/'xsh-release4201fdd5-shared'));D=P(os.environ.get('STAGE2_CANDIDATE',R/'candidate'));E=P(os.environ.get('STAGE2_EVIDENCE',R/'evidence')); sha=lambda b:hashlib.sha256(b).hexdigest()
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

def inputs():
 for n,h in [('xsh','67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'),('xsht','07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9')]:assert sha((B/n).read_bytes())==h
 source=json.load(open(R/'source-cases.json'));model=json.load(open(R/'model-cases.json'));assert len(source)==len(model)==53
 changed=[(a,b) for a,b in zip(source,model) if a!=b];assert len(changed)==1 and changed[0][0]['id']=='list-max-row16' and changed[0][1]==dict(changed[0][0],oracle='scope-hold')
 for line in (R/'combined-source-manifest.tsv').read_text().splitlines():
  name,blob,digest=line.split('\t')
  if name=='lexer.xsh' and D.name!='combined':continue
  assert sha((D/name).read_bytes())==digest,name
 return {c['id']:c for c in model}

def check():
 for f in ('schemas','parser','function_parser','control_parser','pipeline','stage2_compare'):
  run('check-'+f,['check','--format','json',f+'.xsh'],checker=True)

def source_pass(budget,route,baseline=False):
 prefix='baseline-full' if baseline else 'stage2'
 got=run(f'{prefix}.{budget}.{route}',['stage2_compare.xsh','--',R/'model-cases.json',budget],route,cwd=R/'baseline' if baseline else D)
 return list(map(json.loads,got.splitlines()))

def validate(rows,expected):
 assert len(rows)==len(expected)==53
 gaps=[]
 for row in rows:
  c=expected[row['id']]; want=c['oracle']
  if want=='success':
   if not row['admitted'] or not row.get('execution',{}).get('ok'):
    gaps.append((c['id'],row['reason'],row['result']));continue
   x=json.loads(row['result']);assert type(x) is type(c['expected']) and x==c['expected'],(c['id'],x,c['expected'])
  elif want=='runtime':
   if not row['admitted'] or row.get('execution',{}).get('ok') is not False or row['result']!='index-out-of-range':gaps.append((c['id'],row['reason'],row['result']))
  else:
   if row['admitted'] or row['program']['functions']:gaps.append((c['id'],'unexpected-admission',row['result']))
 if gaps:print('GAPS',json.dumps(gaps,ensure_ascii=False),flush=True)
 assert not gaps,'stage2 source gap(s)'

def stage(smoke=False):
 expected=inputs();check(); obs={};old={}
 for budget in ((4096,) if smoke else (4096,16384)):
  for route in (('default',) if smoke else ('default','forced')):
   got=source_pass(budget,route);validate(got,expected);obs[budget,route]=got
   if not smoke:old[budget,route]=source_pass(budget,route,True)
 if smoke:return
 for budget in (4096,16384):
  assert obs[budget,'default']==obs[budget,'forced'] and old[budget,'default']==old[budget,'forced']
  for a,b in zip(old[budget,'default'],obs[budget,'default']):
   if a['admitted']:assert a==b,(a['id'],'old admitted source changed')
 for a,b in zip(obs[4096,'default'],obs[16384,'default']):
  assert a['program']==b['program'] and a['result']==b['result'] and a.get('execution')==b.get('execution')
  if a['admitted']:assert 4096-a['fuel']==16384-b['fuel'],a['id']
 print('all Stage2 source arms and old admitted source equality exact',flush=True)
if __name__=='__main__':
 action=sys.argv[1];inputs()
 if action=='check':check()
 elif action=='smoke':stage(True)
 elif action=='stage':stage()
 else:raise SystemExit('mode')
