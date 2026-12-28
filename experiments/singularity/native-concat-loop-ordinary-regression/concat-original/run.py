from pathlib import Path
import hashlib,json,os,re,resource,subprocess
r=Path(__file__).resolve().parent;tool=r.parent/'xsh-release35e375a9-shared';e=r/'evidence'
sha=lambda b:hashlib.sha256(b).hexdigest()
for file in ('INPUTS.sha256','TOOLCHAIN.sha256'):
 for line in (r/file).read_text().splitlines():
  h,n=line.split('  ',1);assert sha((r/n).read_bytes())==h,n
assert not e.exists();e.mkdir()
home=e/'home';tmp=e/'tmp';home.mkdir();tmp.mkdir()
base={'PATH':'/usr/bin:/bin','HOME':str(home),'TMPDIR':str(tmp),'LC_ALL':'C.UTF-8','XSH_PREPARED_CACHE':'off'}
def cap():resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
def run(n,argv,forced=False):
 env=base.copy()
 if forced:env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
 argv=[str(x) for x in argv]
 receipt={'command':argv,'env':env,'limit_bytes':1024**3,'timeout_s':30,'status':'started'}
 f=e/(n+'.receipt.json');f.write_text(json.dumps(receipt,indent=2)+'\n')
 try:q=subprocess.run(argv,cwd=r,env=env,timeout=30,capture_output=True,preexec_fn=cap)
 except subprocess.TimeoutExpired as x:
  (e/(n+'.stdout')).write_bytes(x.stdout or b'');(e/(n+'.stderr')).write_bytes(x.stderr or b'')
  receipt['status']='timeout';f.write_text(json.dumps(receipt,indent=2)+'\n');raise
 (e/(n+'.stdout')).write_bytes(q.stdout);(e/(n+'.stderr')).write_bytes(q.stderr)
 receipt.update(status=q.returncode,stdout_sha256=sha(q.stdout),stderr_sha256=sha(q.stderr));f.write_text(json.dumps(receipt,indent=2)+'\n')
 print(n,q.returncode,sha(q.stdout),sha(q.stderr),flush=True)
 return q
for n in ('xsh','xsht'):
 q=run(n+'-version',[tool/n,'--version'])
 assert q.returncode==0 and b'35e375a971999a07faafd7267932d69277ee4d91' in q.stdout and not q.stderr,(n,q.stdout,q.stderr)
for case in ('positive','left-fault','right-fault'):
 q=run(case+'-check',[tool/'xsht','check','--format','json',r/(case+'.xsh')])
 assert q.returncode==0 and not q.stdout and re.fullmatch(rb'xsht check: [^\n]+\n',q.stderr),(case,q.returncode,q.stdout,q.stderr)
 for route,forced in [('default',False),('forced',True)]:
  q=run(case+'-'+route,[tool/'xsh',r/(case+'.xsh')],forced)
  if case=='positive':
   assert q.returncode==0 and q.stdout==(r/'expected-positive.stdout').read_bytes() and not q.stderr,(q.returncode,q.stdout,q.stderr)
  elif case=='left-fault':
   assert q.returncode==3 and not q.stdout and b'list index' in q.stderr and b'division by zero' not in q.stderr,(q.returncode,q.stdout,q.stderr)
  else:
   assert q.returncode==3 and not q.stdout and b'division by zero' in q.stderr,(q.returncode,q.stdout,q.stderr)
print('PASS ordinary concat values and first fault; older pinned runtime only',flush=True)
