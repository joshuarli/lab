from pathlib import Path
import hashlib,json,os,subprocess as S,resource
P=Path(__file__).resolve().parent
B=P.parent/'xsh-release4201fdd5-shared'
sha=lambda b:hashlib.sha256(b).hexdigest()
for f,h in [('xsh','67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'),('xsht','07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9')]:assert sha((B/f).read_bytes())==h
for line in (P/'INPUTS.sha256').read_text().splitlines():
 h,f=line.split('  ');assert sha((P/f).read_bytes())==h
def cap():
 resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_FSIZE,(1024**2,1024**2))
def child(stem,cmd,env):
 assert int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))>=1536*1024
 with (E/(stem+'.stdout')).open('xb') as a,(E/(stem+'.stderr')).open('xb') as b:
  try:r=S.run(cmd,env=env,cwd=P,stdout=a,stderr=b,preexec_fn=cap,timeout=5);rc=r.returncode
  except S.TimeoutExpired:rc='timeout'
 out=(E/(stem+'.stdout')).read_bytes();err=(E/(stem+'.stderr')).read_bytes()
 row={'command':list(map(str,cmd)),'env':env,'rc':rc,'stdout_sha256':sha(out),'stderr_sha256':sha(err),'stdout':out.decode(),'stderr':err.decode()}
 (E/(stem+'.json')).write_text(json.dumps(row,ensure_ascii=False)+'\n')
 return rc,out,err
E=P/'evidence';E.mkdir(); expected=json.loads((P/'EXPECTED.json').read_text())
for n,w in expected.items():
 f=P/(n+'.xsh');prior=None
 for route in ('default','forced'):
  env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off','XSH_MODULE_PATH':str(P)}
  if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
  rc,out,err=child(n+'.'+route+'.check',[B/'xsht','check',f],env)
  assert rc==0 and not out and err.startswith(b'xsht check: 1 file in '),(n,route,'check')
  actual=child(n+'.'+route+'.run',[B/'xsh',f],env)
  rc,out,err=actual
  assert rc==w['rc']and out==w['stdout'].encode(),(n,route,rc,out)
  if rc==3:assert b'err: division-by-zero: division by zero' in err and (str(f)+':'+w['span']).encode() in err,(n,route,err)
  else:assert not err
  if prior is not None:assert actual==prior
  prior=actual
  print(n,route,'exact',flush=True)
