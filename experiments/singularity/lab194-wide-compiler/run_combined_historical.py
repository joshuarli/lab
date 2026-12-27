import csv,subprocess as sp,pathlib as P,os,hashlib,resource,json,gzip,time
r=P.Path(__file__).resolve().parent;b=r.parent/'xsh-release4201fdd5-shared/xsh';env=dict(os.environ,XSH_PREPARED_CACHE='off');env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
def limit():resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
with (r/'evidence/combined-historical.jsonl').open('w') as f:
 for item in csv.DictReader((r/'evidence/historical-cases.tsv').open(),delimiter='\t'):
  name=item['file'];src=r/'historical'/name;assert hashlib.sha256(src.read_bytes()).hexdigest()==item['sha256'];p=sp.run(['nice','-n','10',str(b),str(r/'combined/full_compare.xsh'),'--',str(src)],env=env,capture_output=True,timeout=180,preexec_fn=limit);base=gzip.decompress((r/'evidence'/f'{name}.baseline.stdout.gz').read_bytes());(r/'evidence'/f'{name}.combined.stdout.gz').write_bytes(gzip.compress(p.stdout,mtime=0));(r/'evidence'/f'{name}.combined.stderr').write_bytes(p.stderr)
  j=dict(file=name,status=p.returncode,exact=p.stdout==base,stderr=p.stderr.decode(errors='replace'),sha256=hashlib.sha256(p.stdout).hexdigest(),summary=p.stdout.splitlines()[-1].decode(errors='replace') if p.stdout else '');f.write(json.dumps(j,sort_keys=True)+'\n');f.flush(); print(j,flush=True)
  if p.returncode or p.stderr or p.stdout!=base:break
