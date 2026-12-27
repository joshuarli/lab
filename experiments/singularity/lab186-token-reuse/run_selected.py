import subprocess as sp, pathlib as P, os, hashlib, gzip, json, resource
root=P.Path(__file__).resolve().parent;bin=root.parent/'xsh-release4201fdd5-shared/xsh';base_env=dict(os.environ,XSH_PREPARED_CACHE='off');base_env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
def limit(): resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
with (root/'evidence/selected-comparison.jsonl').open('w') as receipt:
 for cohort in ('fleet-bytes-cases','projection-data32','schema143-source35','refusal-controls'):
  for route in ('default','forced'):
   out=[]
   for mode in ('baseline','candidate'):
    env=base_env.copy();
    if route=='forced': env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    p=sp.run(['nice','-n','10',str(bin),str(root/mode/'fuel_compare.xsh'),'--',str(root/'frozen'/f'{cohort}.json')],env=env,capture_output=True,timeout=180,preexec_fn=limit)
    (root/'evidence'/f'{cohort}.{mode}.{route}.stdout.gz').write_bytes(gzip.compress(p.stdout,mtime=0));(root/'evidence'/f'{cohort}.{mode}.{route}.stderr').write_bytes(p.stderr);assert p.returncode==0 and not p.stderr;out.append(p.stdout)
   data=dict(cohort=cohort,route=route,rows=len(out[0].splitlines()),equal=out[0]==out[1],sha256=hashlib.sha256(out[0]).hexdigest());receipt.write(json.dumps(data,sort_keys=True)+'\n');receipt.flush();print(data,flush=True);assert data['equal']
