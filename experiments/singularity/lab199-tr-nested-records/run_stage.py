#!/usr/bin/env python3
"""Reproduce exact bounded stage1 and prior gates; no untrusted IR execution."""
from pathlib import Path as P
import csv,gzip,hashlib,json,os,re,resource,subprocess as S,sys
R=P(__file__).resolve().parent; B=P(os.environ.get('STAGE1_PIN_DIR',R.parent/'xsh-release4201fdd5-shared')); OLD=P(os.environ.get('STAGE1_PRIOR_COMPOSITION',R.parent/'singularity198-private/composition')); FAMILY=P(os.environ.get('STAGE1_FAMILY',R.parent/'singularity199-private/frozen/family.json')); D=P(os.environ.get('STAGE1_CANDIDATE',R/'candidate')); E=P(os.environ.get('STAGE1_EVIDENCE',R/'evidence')); sha=lambda b:hashlib.sha256(b).hexdigest()
def limit():resource.setrlimit(resource.RLIMIT_AS,(1536*1024**2,1536*1024**2))
def run(name,args,route='default',checker=False,cwd=None):
 env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
 if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
 p=S.run(['nice','-n','10',str(B/('xsht' if checker else 'xsh')),*map(str,args)],cwd=D if cwd is None else cwd,env=env,capture_output=True,timeout=180,preexec_fn=limit)
 (E/(name+'.stdout.gz')).write_bytes(gzip.compress(p.stdout,mtime=0));(E/(name+'.stderr')).write_bytes(p.stderr);(E/(name+'.exit')).write_text(str(p.returncode)+'\n')
 print(name,p.returncode,len(p.stdout),sha(p.stdout),flush=True)
 assert p.returncode==0,(name,p.returncode,p.stderr[:500])
 if checker:assert not p.stdout and re.fullmatch(rb'xsht check: [^\n]+\n',p.stderr),(name,p.stdout,p.stderr)
 else:assert not p.stderr,(name,p.stderr)
 return p.stdout

def identity():
 for n,h in [('xsh','67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'),('xsht','07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9')]:assert sha((B/n).read_bytes())==h
 assert sha((R/'stage1-cases.json').read_bytes())=='e9cd43d1f1e0fbd2b30abfb7343f2139dcc6751dfc917232065612a7123d03c2'
 for n in ['control_parser','function_parser','numeric','parser']: assert (D/(n+'.xsh')).read_bytes()==(R/'baseline'/(n+'.xsh')).read_bytes(),n
 expect_lexer=os.environ.get('STAGE1_LEXER_SHA256',sha((R/'baseline'/'lexer.xsh').read_bytes()))
 assert sha((D/'lexer.xsh').read_bytes())==expect_lexer
 for name,digest in [('schemas.xsh','0ba36dd1848efa4ad5206624caff52804667e3978b9a19e91b6a8b4167a6c143'),('pipeline.xsh','8ca1c466ee53a346f57752e96545f6c32b330d835cb2201334bf7b2456f3325a')]:assert sha((D/name).read_bytes())==digest

def stage(smoke=False):
 for f in ('schemas','pipeline','stage1_compare','family_census'):run('check-'+f,['check','--format','json',f+'.xsh'],checker=True)
 cases=json.load(open(R/'stage1-cases.json')); expected={c['id']:c for c in cases}; rows={}
 for budget in ((4096,) if smoke else (4096,16384)):
  for route in (('default',) if smoke else ('default','forced')):
   out=run(f'stage1.{budget}.{route}',['stage1_compare.xsh','--',R/'stage1-cases.json',budget],route)
   rows[budget,route]=list(map(json.loads,out.splitlines()));assert len(rows[budget,route])==len(cases)
   for row in rows[budget,route]:
    c=expected[row['id']]
    if c['oracle']=='success':
     if not row['admitted'] or row.get('execution',{}).get('ok') is not True: print('REFUSAL OR FAULT',row['id'],row['reason'],row['result'],flush=True);continue
     v=json.loads(row['result']);assert type(v) is type(c['expected']) and v==c['expected'],(row['id'],v,c['expected'])
    else:assert not row['admitted'] and not row['program']['functions'],(c['id'],row)
   assert all(row['admitted'] and row.get('execution',{}).get('ok') is True for row in rows[budget,route] if expected[row['id']]['oracle']=='success'),'positive source refusal or fault'
 if smoke:return
 assert rows[4096,'default']==rows[4096,'forced'] and rows[16384,'default']==rows[16384,'forced']
 for a,b in zip(rows[4096,'default'],rows[16384,'default']):
  assert a['id']==b['id'] and a['program']==b['program'] and a['result']==b['result'] and a.get('execution')==b.get('execution')
  if a['admitted']:assert 4096-a['fuel']==16384-b['fuel']
 for route in ('default','forced'):
  out=run(f'family-census.{route}',['family_census.xsh','--',FAMILY],route)
  got=list(map(json.loads,out.splitlines())); assert len(got)==69 and all(not row['program']['admitted'] and not row['program']['functions'] for row in got)
  print('family first refusals',route,sorted({row['program']['reason'] for row in got}),flush=True)

def old(name,args,route='default',resume=False):
 want=gzip.decompress((OLD/'evidence'/(name+'.stdout.gz')).read_bytes())
 if resume and (E/(name+'.exit')).is_file() and (E/(name+'.exit')).read_text()=='0\n':
  out=gzip.decompress((E/(name+'.stdout.gz')).read_bytes())
  assert not (E/(name+'.stderr')).read_bytes() and out==want,(name,'existing raw mismatch')
  print('preserved exact prior treatment',name,sha(out),flush=True);return
 out=run(name,args,route);assert out==want,(name,sha(out),sha(want))

def scope_extension():
 f=R/'scope-extension.json';assert sha(f.read_bytes())=='2e877c5bb4077bcfd756429d417ce7ee99e612ccfde232a6ac5637f2607bbc93'
 c=json.load(open(f))[0]; src=R/'cases'/'scope-extension.xsh';src.write_text(c['source'])
 with (E/'scope-reference.jsonl').open('w') as receipt:
  for route in ('default','forced'):
   env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
   if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
   check=S.run([str(B/'xsht'),'check',str(src)],env=env,capture_output=True,text=True,timeout=15,preexec_fn=limit)
   row=dict(id=c['id'],route=route,check_rc=check.returncode,check_stdout=check.stdout,check_stderr=check.stderr)
   assert check.returncode==0,row
   ref=S.run([str(B/'xsh'),str(src)],env=env,capture_output=True,text=True,timeout=15,preexec_fn=limit)
   row.update(rc=ref.returncode,stdout=ref.stdout,stderr=ref.stderr);receipt.write(json.dumps(row,ensure_ascii=False)+'\n');assert ref.returncode==0 and ref.stdout=='1\n' and not ref.stderr,row
 arms={}
 for budget in (4096,16384):
  for route in ('default','forced'):
   r=json.loads(run(f'scope-extension.{budget}.{route}',['stage1_compare.xsh','--',f,budget],route));arms[budget,route]=r
   assert r['admitted'] and r['execution']['ok'] and r['result']=='1' and not r['reason'],r
 assert arms[4096,'default']==arms[4096,'forced'] and arms[16384,'default']==arms[16384,'forced']
 a,b=arms[4096,'default'],arms[16384,'default'];assert a['program']==b['program'] and a['execution']==b['execution'] and 4096-a['fuel']==16384-b['fuel']

def superseding_historical(original,name):
 f=R/'schema135-090.superseding.json';assert sha(f.read_bytes())=='0e20c870277539c3e7ff3e48ff7bc80724143e67a47c312d2b0d078fc610b57b'
 before=json.load(open(original));after=json.load(open(f));assert len(before)==len(after)==30
 changed=[(a,b) for a,b in zip(before,after) if a!=b];assert len(changed)==1
 a,b=changed[0];assert a['id']=='scope-nested-type' and a['oracle']=='refuse' and b==dict(a,oracle='success')
 out=run(name,['full_compare.xsh','--',f]);want=gzip.decompress((OLD/'evidence'/(name+'.stdout.gz')).read_bytes());old_rows=want.splitlines();new_rows=out.splitlines();assert len(old_rows)==len(new_rows)==31
 diffs=[(x,y) for x,y in zip(old_rows[:-1],new_rows[:-1]) if x!=y];assert len(diffs)==1
 a,b=map(json.loads,diffs[0]);assert a['id']==b['id']=='scope-nested-type' and not a['program']['admitted'] and a['program']['reason']=='record-fields' and b['program']['admitted'] and not b['program']['reason']
 scope=json.loads(gzip.decompress((E/'scope-extension.4096.default.stdout.gz').read_bytes()));assert scope['program']==b['program']
 assert old_rows[-1]==b'cases=30 success=7 runtime=1 budget=0 refusals=11 holds=11 exact_mode_comparisons=24 errors=0'
 assert new_rows[-1]==b'cases=30 success=8 runtime=1 budget=0 refusals=10 holds=11 exact_mode_comparisons=27 errors=0'
 print('one authorized new historical scope row, remaining 29 exact',flush=True)

def owned_controls():
 run('check-stage1_types',['check','--format','json','stage1_types.xsh'],checker=True)
 outs=[]
 for route in ('default','forced'):
  outs.append(run('owned-program-controls.'+route,['stage1_types.xsh','--',R/'owned-program-controls.json'],route))
 assert outs[0]==outs[1] and len(outs[0].splitlines())==20
 legacy=[]
 for route in ('default','forced'):
  legacy.append(run('legacy-nested-schema-control.'+route,['stage1_types.xsh','--',R/'legacy-nested-schema-control.json'],route))
 assert legacy[0]==legacy[1] and len(legacy[0].splitlines())==1


def lab201():
 probe=P(os.environ.get('STAGE1_PROBE_DIR',R/'lab201-probe'));fixture=P(os.environ.get('STAGE1_FIXED_FIXTURE',R.parent/'singularity201-private/frozen/fixed-actual.json'))
 assert sha(fixture.read_bytes())=='a948823b119d3a591ab5bfbeb3758f551d773d7fd51ef74ee3115b86d46c797a'
 assert sha((probe/'lexer.xsh').read_bytes())=='265c7d207db57cb17551072f0f249292e0a6b631dd8ee761f11cc7f9dc3696f8' and (probe/'lexer.xsh').read_bytes().startswith((D/'lexer.xsh').read_bytes())
 assert (probe/'numeric.xsh').read_bytes()==(D/'numeric.xsh').read_bytes() and sha((probe/'fixed_compare.xsh').read_bytes())=='94b50ad754a56ab8952bbbd28f5ed95e86c0c4d5d09965951b6cf209b47dd57b'
 run('check-lab201-fixed',['check','--format','json','fixed_compare.xsh'],checker=True,cwd=probe)
 for route in ('default','forced'):
  out=run(f'lab201-fixed.{route}',['fixed_compare.xsh','--',fixture],route,cwd=probe)
  assert len(out.splitlines())==4402 and sha(out)=='b97c4cb2e46fec3517a2afb4f4cbf3618f0ac573c33341183d807ce651151d1a'

def prior(resume=False):
 for rel in ('parser','lexer','control_parser','function_parser','numeric','full_compare','qualify_family','qualify_additional','fuel_controls','type_controls','lex_compare','prefix_compare'):
  run('check-'+rel,['check','--format','json',rel+'.xsh'],checker=True)
 for route in ('default','forced'):
  for case,script in [('lexical-controls','lex_compare.xsh'),('independent-lex','lex_compare.xsh'),('prefix-actual','prefix_compare.xsh')]:
   old(f'{case}.{route}.composition',[script,'--',OLD/'frozen'/f'{case}.json'],route,resume)
 for x in csv.DictReader((OLD/'historical-cases.tsv').open(),delimiter='\t'):
  n=x['file'];p=OLD/'historical'/n;assert sha(p.read_bytes())==x['sha256']
  if n=='schema135-090.json':superseding_historical(p,n+'.composed.historical')
  else:old(n+'.composed.historical',['full_compare.xsh','--',p],resume=resume)
 for script in ('fuel_controls.xsh','type_controls.xsh'):
  for route in ('default','forced'):old(f'{script}.{route}.composition',[script],route,resume)
 for name in ('full-family-cases','extension-controls','preregistered-cases','feature-cases','additional-controls-final'):
  for budget in (4096,16384):
   for route in ('default','forced'):
    script='qualify_additional.xsh' if name=='additional-controls-final' else 'qualify_family.xsh'
    old(f'{name}.{budget}.{route}.composition',[script,'--',OLD/'frozen'/f'{name}.json',budget],route,resume)
if __name__=='__main__':
 identity();action=sys.argv[1]
 if action=='smoke':stage(True)
 elif action=='stage':stage()
 elif action=='scope':scope_extension()
 elif action=='controls':owned_controls()
 elif action=='lab201':lab201()
 elif action=='prior':prior('--resume' in sys.argv[2:])
 else:raise SystemExit('mode')
