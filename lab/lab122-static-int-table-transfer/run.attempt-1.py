import pathlib,hashlib,json,os,signal,subprocess,time
P=pathlib.Path
W=P.cwd()/'lab122-static-table';F=W/'fixture';R=W/'raw';R.mkdir(exist_ok=False)
BIN=P.cwd()/'singularity-mir-trancheA-cases-4201fdd5/release4201-bin';X=BIN/'xsh';T=BIN/'xsht'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(X.read_bytes())=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
assert sha(T.read_bytes())=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
manifest=json.loads((F/'manifest.json').read_text())
expected=(F/'expected.stdout').read_bytes();assert sha(expected)==manifest['expected_stdout_sha']
# Freeze read-only working input before every run.
files={p.name:sha(p.read_bytes()) for p in F.iterdir() if p.is_file()}
(R/'inputs.json').write_text(json.dumps(files,sort_keys=True,indent=2)+'\n')
memory=lambda:int(next(x.split()[1] for x in P('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
def invoke(case,script,mode=None,forced=False,stats=False):
 d=R/case;d.mkdir()
 for n in ['home','cache','tmp']:(d/n).mkdir()
 env={'PATH':str(BIN)+':/usr/bin:/bin','LANG':'C','HOME':str(d/'home'),'TMPDIR':str(d/'tmp'),'XDG_CACHE_HOME':str(d/'cache'),'XSH_MODULE_PATH':str(F),'XSH_PREPARED_CACHE':'off'}
 if forced:env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
 argv=[str(T if stats else X)]
 if stats:argv+=['runtime-stats','--json',str(d/'stats.json')]
 argv+=[script]
 if mode:argv+=['--',mode]
 samples=[memory()];assert samples[0]>=1572864
 guard=None;start=time.monotonic()
 with (d/'stdout').open('wb') as out,(d/'stderr').open('wb') as err:
  p=subprocess.Popen(['nice','-n','10',*argv],cwd=F,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
  while p.poll() is None:
   samples.append(memory())
   if samples[-1]<1572864:guard='memory'
   if time.monotonic()-start>45:guard=guard or 'timeout'
   if guard:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    break
   time.sleep(.05)
  rc=p.wait()
 samples.append(memory())
 result={'argv':argv,'status':rc,'guard':guard,'min_available_kib':min(samples),'forced':forced,'source':str(F)}
 (d/'receipt.json').write_text(json.dumps(result,sort_keys=True)+'\n')
 assert {p.name:sha(p.read_bytes()) for p in F.iterdir() if p.is_file()}==files
 print(case,rc,flush=True)
 assert guard is None and rc==0,(case,(d/'stderr').read_text(),(d/'stdout').read_text())
 assert (d/'stdout').read_bytes()==(b'static i64 controls ok\n' if script=='controls.xsh' else expected),case
 assert not (d/'stderr').read_bytes(),case
 if stats:
  st=json.loads((d/'stats.json').read_text());assert st['tracking_active'] and st['status']==0 and st['stderr_bytes']==0
  print(case,st['execution'],st['construction'],flush=True)
for forced in [False,True]:
 invoke('controls-'+('forced' if forced else 'default'),'controls.xsh',forced=forced)
 for mode in ['reference','decoded']:
  invoke(mode+'-'+('forced' if forced else 'default'),'main.xsh',mode,forced=forced)
for i,mode in enumerate(['reference','decoded','decoded','reference']):
 invoke('stats-'+str(i)+'-'+mode,'main.xsh',mode,stats=True)
(R/'gate-status').write_text('all correctness and ABBA allocation controls passed\n')
