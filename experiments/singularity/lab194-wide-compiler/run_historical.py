import csv, subprocess as sp, pathlib as P, os, hashlib, time, gzip, json, resource
root=P.Path(__file__).resolve().parent
bin=root.parent/'xsh-release4201fdd5-shared/xsh'; env=dict(os.environ,XSH_PREPARED_CACHE='off');env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
def limit(): resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
with (root/'evidence/historical-comparison.jsonl').open('w') as receipt:
 for row in csv.DictReader((root/'evidence/historical-cases.tsv').open(),delimiter='\t'):
  rel=row['file']; source=root/'historical'/rel; assert hashlib.sha256(source.read_bytes()).hexdigest()==row['sha256']; result={}; outs=[]
  for mode in ('baseline','candidate'):
   cmd=['nice','-n','10',str(bin),str(root/mode/'full_compare.xsh'),'--',str(source)]; start=time.monotonic(); p=sp.run(cmd,env=env,capture_output=True,timeout=180,preexec_fn=limit); elapsed=time.monotonic()-start
   gz=root/'evidence'/f'{rel}.{mode}.stdout.gz';gz.write_bytes(gzip.compress(p.stdout,mtime=0)); (root/'evidence'/f'{rel}.{mode}.stderr').write_bytes(p.stderr)
   result[mode]={'status':p.returncode,'seconds':round(elapsed,3),'stdout_sha256':hashlib.sha256(p.stdout).hexdigest(),'stderr_sha256':hashlib.sha256(p.stderr).hexdigest(),'summary':p.stdout.splitlines()[-1].decode(errors='replace') if p.stdout else ''};outs.append(p.stdout)
  result['equal']=outs[0]==outs[1];result['file']=rel;receipt.write(json.dumps(result,sort_keys=True)+'\n');receipt.flush();print(rel,result['equal'],result['baseline']['summary'],flush=True)
  if not result['equal'] or any(result[m]['status']!=0 for m in ('baseline','candidate')): break
