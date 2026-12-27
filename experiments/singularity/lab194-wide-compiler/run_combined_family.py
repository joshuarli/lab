import pathlib as P,subprocess as sp,os,json,hashlib,gzip,resource
r=P.Path(__file__).resolve().parent;b=r.parent/'xsh-release4201fdd5-shared/xsh'
def limit():resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
def run(script,args,route):
 e=dict(os.environ,XSH_PREPARED_CACHE='off');e.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
 if route=='forced':e['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
 return sp.run(['nice','-n','10',str(b),str(r/'combined'/script),'--',*map(str,args)],env=e,capture_output=True,timeout=180,preexec_fn=limit)
with (r/'evidence/combined-family.jsonl').open('w') as f:
 for script in ('fuel_controls.xsh','type_controls.xsh'):
  for route in ('default','forced'):
   p=run(script,[],route); out=r/'evidence'/f'{script}.{route}';P.Path(str(out)+'.combined.stdout').write_bytes(p.stdout);P.Path(str(out)+'.combined.stderr').write_bytes(p.stderr);assert p.returncode==0 and p.stdout==P.Path(str(out)+'.stdout').read_bytes() and not p.stderr;print(script,route,p.stdout.decode(),flush=True)
 for name in ('full-family-cases','extension-controls','preregistered-cases','feature-cases','additional-controls-final'):
  for budget in (4096,16384):
   for route in ('default','forced'):
    p=run('qualify_additional.xsh' if name=='additional-controls-final' else 'qualify_family.xsh',[r/'frozen'/f'{name}.json',budget],route);out=r/'evidence'/f'{name}.{budget}.{route}';P.Path(str(out)+'.combined.stdout.gz').write_bytes(gzip.compress(p.stdout,mtime=0));P.Path(str(out)+'.combined.stderr').write_bytes(p.stderr);expected=gzip.decompress(P.Path(str(out)+'.stdout.gz').read_bytes());row=dict(file=name,budget=budget,route=route,rows=len(p.stdout.splitlines()),status=p.returncode,exact=p.stdout==expected,sha256=hashlib.sha256(p.stdout).hexdigest());f.write(json.dumps(row,sort_keys=True)+'\n');f.flush();print(row,flush=True);assert p.returncode==0 and not p.stderr and p.stdout==expected
