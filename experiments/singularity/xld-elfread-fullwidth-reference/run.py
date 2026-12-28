from pathlib import Path
import hashlib,json,os,resource,subprocess as S,shutil
P=Path(__file__).resolve().parent
B=P.parent/'xsh-release34d13701-shared'
R=P.parent/'rustup/toolchains/nightly-2026-11-09-x86_64-unknown-linux-gnu'
sha=lambda b:hashlib.sha256(b).hexdigest()
for line in (P/'INPUTS.sha256').read_text().splitlines():
 h,f=line.split('  ');assert sha((P/f).read_bytes())==h
for f,h in [('xsh','97807843b025a8194718a85f7beb5da2a6678261fa739e20995b1ab5bb6d4ad8'),('xsht','2ef6ee8fd31b3134ad2c1e617271bf8cdc4830fca0226b665c8cca8d289e1fd9')]:assert sha((B/f).read_bytes())==h
E=P/'evidence';E.mkdir()
def child(label,cmd,env,seconds=5,gib=1):
 assert int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))>=1536*1024
 assert shutil.disk_usage(P).free>=1024**3
 def cap():
  size=int(gib*1024**3);resource.setrlimit(resource.RLIMIT_AS,(size,size));resource.setrlimit(resource.RLIMIT_FSIZE,(16*1024**2,16*1024**2))
 with (E/(label+'.stdout')).open('xb') as a,(E/(label+'.stderr')).open('xb') as b:
  try:rc=S.run(cmd,env=env,cwd=P,stdout=a,stderr=b,preexec_fn=cap,timeout=seconds).returncode
  except S.TimeoutExpired:rc='timeout'
 out=(E/(label+'.stdout')).read_bytes();err=(E/(label+'.stderr')).read_bytes()
 (E/(label+'.json')).write_text(json.dumps(dict(command=list(map(str,cmd)),env=env,rc=rc,stdout_sha256=sha(out),stderr_sha256=sha(err),stdout=out.decode(errors='replace'),stderr=err.decode(errors='replace')))+'\n')
 return rc,out,err
for route in ('default','forced'):
 env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
 if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
 rc,out,err=child(route+'.check',[B/'xsht','check',P/'fullwidth.xsh'],env)
 assert rc==0 and not out and err.startswith(b'xsht check: 1 file in ')
 for seed in (1,19):
  rc,out,err=child(f'{route}.{seed}',[B/'xsh',P/'fullwidth.xsh','--',str(seed)],env)
  assert rc==0 and out==(P/f'EXPECTED-{seed}.txt').read_bytes() and not err,(route,seed,rc,out,err)
  print(route,seed,'46 exact rows',flush=True)
for f,h in [('bin/rustc','ca9d833d09469a534ca1449e71ca9961608409cdb257df96cf8035338fac28de'),('lib/librustc_driver-f21b5e769b80ce6a.so','ace7e2aa6ae11ca4c9b1edaf70701fc9390de38dd86bcf16bb8f22d5e658bd72'),('lib/libLLVM.so.23.1-rust-1.102.0-nightly','5b12901d3a06a2eca8eae8e0781f678a6b2213740e2754f90dc22aef3f23dc21')]:assert sha((R/f).read_bytes())==h
env={'PATH':'/usr/bin:/bin','LD_LIBRARY_PATH':str(R/'lib')}
outbin=E/'fullwidth-local-gnu'
rc,out,err=child('rust.compile',[R/'bin/rustc','-O','-C','overflow-checks=yes','--edition=2021','--target','x86_64-unknown-linux-gnu',P/'fullwidth.rs','-o',outbin],env,10,1.5)
assert rc==0 and not out and not err,('compile',rc,err)
for seed in (1,19):
 rc,out,err=child(f'rust.{seed}',[outbin,str(seed)],env)
 assert rc==0 and out==(P/f'EXPECTED-{seed}.txt').read_bytes() and not err,(seed,rc,out,err)
 print('rust',seed,'46 exact rows',flush=True)
