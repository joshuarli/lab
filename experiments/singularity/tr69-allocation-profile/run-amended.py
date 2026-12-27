from pathlib import Path
import hashlib,json,subprocess,os,resource,shutil
p=Path(__file__).resolve().parent
pins=p.parent/'xsh-release4201fdd5-shared'
e=p/'evidence-amended'
sha=lambda b:hashlib.sha256(b).hexdigest()
def verify():
 for line in (p/'INPUTS.sha256').read_text().splitlines():
  h,n=line.split('  ',1);q=p/n;assert q.is_file() and not q.is_symlink() and sha(q.read_bytes())==h,n
 for n,h in [('xsh','67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'),('xsht','07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9')]:assert sha((pins/n).read_bytes())==h
def snap():
 mem=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
 return dict(mem=mem,disk_free=shutil.disk_usage(p).free,cpu=Path('/proc/stat').read_text().splitlines()[0],load=Path('/proc/loadavg').read_text(),pressure=Path('/proc/pressure/cpu').read_text() if Path('/proc/pressure/cpu').exists() else None)
def cap():resource.setrlimit(resource.RLIMIT_AS,(1536*1024**2,1536*1024**2))
assert not e.exists();verify();e.mkdir()
for label in ('A1','A2'):
 pre=snap();assert pre['mem']>=1536*1024 and pre['disk_free']>=400*1024**2
 f=e/(label+'.profile.json')
 env=dict(os.environ,XSH_PREPARED_CACHE='off');env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
 cmd=['nice','-n','10',str(pins/'xsht'),'profile','--json',str(f),'--quiet','measure.xsh','--',str(p/'frozen/tr69.json'),'whole']
 receipt=dict(command=cmd,cwd=str(p/'B'),before=pre,status='started')
 rf=e/(label+'.receipt.json');rf.write_text(json.dumps(receipt,indent=2)+'\n')
 try:r=subprocess.run(cmd,cwd=p/'B',env=env,capture_output=True,timeout=180,preexec_fn=cap)
 except subprocess.TimeoutExpired as err:
  (e/(label+'.stdout')).write_bytes(err.stdout or b'');(e/(label+'.stderr')).write_bytes(err.stderr or b'');receipt['status']='timeout';rf.write_text(json.dumps(receipt,indent=2)+'\n');raise
 (e/(label+'.stdout')).write_bytes(r.stdout);(e/(label+'.stderr')).write_bytes(r.stderr);receipt.update(after=snap(),status=r.returncode,stdout_sha256=sha(r.stdout),stderr_sha256=sha(r.stderr));rf.write_text(json.dumps(receipt,indent=2)+'\n')
 assert r.returncode==0 and r.stdout==(p/'expected.stdout').read_bytes() and not r.stderr,(label,r.returncode)
 d=json.loads(f.read_bytes());assert d['complete'] and d['execution_status']==0 and d['completeness']['dropped']==0 and d['completeness']['omitted_path_calls']==0
 print(label,'raw',sha(f.read_bytes()),len(d['sites']),len(d['edges']),flush=True)
verify()
