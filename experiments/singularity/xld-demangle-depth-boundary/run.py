from pathlib import Path
import resource,subprocess as S,hashlib,json,shutil
P=Path(__file__).resolve().parent
B=P.parent/'xsh-release34d13701-shared/xsh'
sha=lambda b:hashlib.sha256(b).hexdigest()
for l in (P/'INPUTS.sha256').read_text().splitlines():
 h,f=l.split('  ');assert sha((P/f).read_bytes())==h
assert sha(B.read_bytes())=='97807843b025a8194718a85f7beb5da2a6678261fa739e20995b1ab5bb6d4ad8'
assert int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))>=1536*1024
assert shutil.disk_usage(P).free>=1024**3
E=P/'evidence';E.mkdir()
env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
cmd=[B,P/'probe.xsh']
def cap():
 resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_FSIZE,(1024**2,1024**2))
with (E/'ordinary.stdout').open('xb') as a,(E/'ordinary.stderr').open('xb') as b:
 try:rc=S.run(cmd,env=env,cwd=P,stdout=a,stderr=b,preexec_fn=cap,timeout=10).returncode
 except S.TimeoutExpired:rc='timeout'
out=(E/'ordinary.stdout').read_bytes();err=(E/'ordinary.stderr').read_bytes()
(E/'ordinary.json').write_text(json.dumps(dict(command=list(map(str,cmd)),env=env,rc=rc,stdout_sha256=sha(out),stderr_sha256=sha(err),stdout=out.decode(errors='replace'),stderr=err.decode(errors='replace')))+'\n')
assert rc==0 and out==(P/'EXPECTED.txt').read_bytes() and not err,(rc,sha(out),err[:1000])
print('13 exact ordinary lines, rc0 empty stderr')
