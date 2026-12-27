import pathlib as P,subprocess as sp,os,json,resource,hashlib
r=P.Path(__file__).resolve().parent; b=r.parent/'xsh-release4201fdd5-shared/xsh'
def limit():resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
for name in ('preregistered-cases','feature-cases','full-family-cases','extension-controls'):
 for route in ('default','forced'):
  e=dict(os.environ,XSH_PREPARED_CACHE='off');e.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
  if route=='forced':e['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
  p=sp.run(['nice','-n','10',str(b),str(r/'baseline/probe.xsh'),'--',str(r/'frozen'/f'{name}.json')],env=e,capture_output=True,timeout=180,preexec_fn=limit);(r/'evidence'/f'{name}.{route}.baseline.stdout').write_bytes(p.stdout);(r/'evidence'/f'{name}.{route}.baseline.stderr').write_bytes(p.stderr);assert p.returncode==0 and not p.stderr;d=[json.loads(x) for x in p.stdout.splitlines()]; print(name,route,len(d),sum(x['admitted'] for x in d),hashlib.sha256(p.stdout).hexdigest(),flush=True)
