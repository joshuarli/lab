#!/usr/bin/env python3
"""Reproduce exact bounded stage1 and prior gates; no untrusted IR execution."""
from pathlib import Path as P
import csv,gzip,hashlib,json,os,re,resource,subprocess as S,sys
R=P(__file__).resolve().parent; B=R.parent/'xsh-release4201fdd5-shared'; OLD=R.parent/'singularity198-private/composition'; D=R/'candidate'; E=R/'evidence'; sha=lambda b:hashlib.sha256(b).hexdigest()
def limit():resource.setrlimit(resource.RLIMIT_AS,(1536*1024**2,1536*1024**2))
def run(name,args,route='default',checker=False):
 env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
 if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
 p=S.run(['nice','-n','10',str(B/('xsht' if checker else 'xsh')),*map(str,args)],cwd=D,env=env,capture_output=True,timeout=180,preexec_fn=limit)
 (E/(name+'.stdout.gz')).write_bytes(gzip.compress(p.stdout,mtime=0));(E/(name+'.stderr')).write_bytes(p.stderr);(E/(name+'.exit')).write_text(str(p.returncode)+'\n')
 print(name,p.returncode,len(p.stdout),sha(p.stdout),flush=True)
 assert p.returncode==0,(name,p.returncode,p.stderr[:500])
 if checker:assert not p.stdout and re.fullmatch(rb'xsht check: [^\n]+\n',p.stderr),(name,p.stdout,p.stderr)
 else:assert not p.stderr,(name,p.stderr)
 return p.stdout

def identity():
 for n,h in [('xsh','67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'),('xsht','07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9')]:assert sha((B/n).read_bytes())==h
 assert sha((R/'stage1-cases.json').read_bytes())=='e9cd43d1f1e0fbd2b30abfb7343f2139dcc6751dfc917232065612a7123d03c2'
 for n in ['control_parser','function_parser','lexer','numeric','parser']: assert (D/(n+'.xsh')).read_bytes()==(R/'baseline'/(n+'.xsh')).read_bytes(),n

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
  out=run(f'family-census.{route}',['family_census.xsh','--',R.parent/'singularity199-private/frozen/family.json'],route)
  got=list(map(json.loads,out.splitlines())); assert len(got)==69 and all(not row['program']['admitted'] and not row['program']['functions'] for row in got)
  print('family first refusals',route,sorted({row['program']['reason'] for row in got}),flush=True)

def old(name,args,route='default'):
 out=run(name,args,route);want=gzip.decompress((OLD/'evidence'/(name+'.stdout.gz')).read_bytes());assert out==want,(name,sha(out),sha(want))

def prior():
 for rel in ('parser','lexer','control_parser','function_parser','numeric','full_compare','qualify_family','qualify_additional','fuel_controls','type_controls','lex_compare','prefix_compare'):
  run('check-'+rel,['check','--format','json',rel+'.xsh'],checker=True)
 for route in ('default','forced'):
  for case,script in [('lexical-controls','lex_compare.xsh'),('independent-lex','lex_compare.xsh'),('prefix-actual','prefix_compare.xsh')]:
   old(f'{case}.{route}.composition',[script,'--',OLD/'frozen'/f'{case}.json'],route)
 for x in csv.DictReader((OLD/'historical-cases.tsv').open(),delimiter='\t'):
  n=x['file'];p=OLD/'historical'/n;assert sha(p.read_bytes())==x['sha256'];old(n+'.composed.historical',['full_compare.xsh','--',p])
 for script in ('fuel_controls.xsh','type_controls.xsh'):
  for route in ('default','forced'):old(f'{script}.{route}.composition',[script],route)
 for name in ('full-family-cases','extension-controls','preregistered-cases','feature-cases','additional-controls-final'):
  for budget in (4096,16384):
   for route in ('default','forced'):
    script='qualify_additional.xsh' if name=='additional-controls-final' else 'qualify_family.xsh'
    old(f'{name}.{budget}.{route}.composition',[script,'--',OLD/'frozen'/f'{name}.json',budget],route)
if __name__=='__main__':
 identity();action=sys.argv[1]
 if action=='smoke':stage(True)
 elif action=='stage':stage()
 elif action=='prior':prior()
 else:raise SystemExit('mode')
