from pathlib import Path
import hashlib,json,os,resource,subprocess as S,shutil
P=Path(__file__).resolve().parent
Q=P.parent
B=Q.parent/'xsh-release34d13701-shared'
R=Q.parent/'rustup/toolchains/nightly-2026-11-09-x86_64-unknown-linux-gnu'
sha=lambda b:hashlib.sha256(b).hexdigest()
for f,h in [('xsh','97807843b025a8194718a85f7beb5da2a6678261fa739e20995b1ab5bb6d4ad8'),('xsht','2ef6ee8fd31b3134ad2c1e617271bf8cdc4830fca0226b665c8cca8d289e1fd9')]: assert sha((B/f).read_bytes())==h
for man in ('PROSPECTIVE.sha256','CONTROLS.sha256','CANDIDATE.sha256'):
 for line in (Q/man).read_text().splitlines():
  h,f=line.split('  ');assert sha((Q/f).read_bytes())==h
for line in (P/'INPUTS.sha256').read_text().splitlines():
 h,f=line.split('  ');assert sha((P/f).read_bytes())==h
E=P/'evidence'; E.mkdir()
def guard():
 assert int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))>=1536*1024
 assert shutil.disk_usage(P).free>=1024**3
def child(stem,cmd,env,seconds=5,gib=1):
 guard()
 def cap():
  size=int(gib*1024**3);resource.setrlimit(resource.RLIMIT_AS,(size,size));resource.setrlimit(resource.RLIMIT_FSIZE,(16*1024**2,16*1024**2))
 with (E/(stem+'.stdout')).open('xb') as a,(E/(stem+'.stderr')).open('xb') as b:
  try: rc=S.run(cmd,env=env,cwd=P,stdout=a,stderr=b,preexec_fn=cap,timeout=seconds).returncode
  except S.TimeoutExpired:rc='timeout'
 out=(E/(stem+'.stdout')).read_bytes();err=(E/(stem+'.stderr')).read_bytes()
 row={'command':list(map(str,cmd)),'env':env,'rc':rc,'stdout_sha256':sha(out),'stderr_sha256':sha(err),'stdout':out.decode(errors='replace'),'stderr':err.decode(errors='replace')}
 (E/(stem+'.json')).write_text(json.dumps(row,ensure_ascii=False)+'\n')
 return rc,out,err
C=Q/'prospective/controls'
expected=[
 ('success',C/'index-success.xsh',[],0,'11 33 91 7\n',None,None),
 *[(f'fault-{j}',C/'index-fault.xsh',[index,mode],3,'','index-out-of-range: list index','2:3-2:16') for j,(index,mode) in enumerate([('-1','full'),('3','full'),('-9223372036854775808','full'),('9223372036854775807','full'),('0','empty')])],
 ('order-base',C/'index-order.xsh',['base'],3,'','index-out-of-range: list index','2:3-2:12'),
 ('order-index',C/'index-order.xsh',['index'],3,'','division-by-zero: division by zero','5:10-5:15'),
 ('shortcircuit',C/'index-shortcircuit.xsh',[],0,'false true true false\n',None,None)
]
vary=[x for x in json.loads((Q/'prospective/VARYING-ORACLE.json').read_text()) if x['blocks']==4]
for x in vary:
 expected.append((f"vary-{x['kernel']}-{x['seed']}",Q/'prospective/varying.xsh',[x['kernel'],str(x['blocks']),str(x['seed'])],0,x['expected_stdout'],None,None))
check_seen=set()
for label,f,args,wrc,wout,kind,span in expected:
 prior=None
 for route in ('default','forced'):
  env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
  if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
  if (f,route) not in check_seen:
   rc,out,err=child(f'{label}.{route}.check',[B/'xsht','check',f],env)
   assert rc==0 and not out and err.startswith(b'xsht check: 1 file in '),(label,route,'checker')
   check_seen.add((f,route))
  actual=child(f'{label}.{route}.run',[B/'xsh',f,'--',*args],env)
  rc,out,err=actual
  assert rc==wrc and out==wout.encode(),(label,route,rc,out)
  if rc==3:
   assert f'err: {kind}'.encode() in err and f'{f}:{span}'.encode() in err,(label,route,err)
  else:assert not err,(label,route,err)
  if prior is not None:assert actual==prior,(label,route,'mode')
  prior=actual
  print(label,route,'exact',flush=True)
# Functional comparator only after complete ordinary gate.
rustc=R/'bin/rustc'
assert sha(rustc.read_bytes())=='ca9d833d09469a534ca1449e71ca9961608409cdb257df96cf8035338fac28de'
for f,h in [('lib/librustc_driver-f21b5e769b80ce6a.so','ace7e2aa6ae11ca4c9b1edaf70701fc9390de38dd86bcf16bb8f22d5e658bd72'),('lib/libLLVM.so.23.1-rust-1.102.0-nightly','5b12901d3a06a2eca8eae8e0781f678a6b2213740e2754f90dc22aef3f23dc21')]:assert sha((R/f).read_bytes())==h
env={'PATH':'/usr/bin:/bin','LD_LIBRARY_PATH':str(R/'lib')}
outbin=E/'varying-local-gnu'
rc,out,err=child('rust.compile',[rustc,'-O','-C','overflow-checks=yes','--target','x86_64-unknown-linux-gnu','-A','dead_code',Q/'prospective/varying.rs','-o',outbin],env,10,1.5)
assert rc==0 and not out and not err,('rust.compile',rc,err)
for x in vary:
 label=f"rust.{x['kernel']}.{x['seed']}"
 rc,out,err=child(label,[outbin,x['kernel'],str(x['blocks']),str(x['seed'])],env)
 assert rc==0 and out==x['expected_stdout'].encode() and not err,(label,rc,out,err)
 print(label,'exact',flush=True)
