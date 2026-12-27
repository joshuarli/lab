import csv, subprocess as sp, pathlib as P, os, hashlib, time, json, resource
root=P.Path(__file__).resolve().parent
bin=root.parent/'xsh-release4201fdd5-shared/xsh'; env=dict(os.environ,XSH_PREPARED_CACHE='off');env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
def limit(): resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
rows=list(csv.DictReader((root/'evidence/frozen-inputs.tsv').open(),delimiter='\t'))+[{'file':'refusal-controls.json','sha256':hashlib.sha256((root/'frozen/refusal-controls.json').read_bytes()).hexdigest()}]
with (root/'evidence/ast-comparison.jsonl').open('w') as receipt:
 for row in rows:
  inp=root/'frozen'/row['file'];assert hashlib.sha256(inp.read_bytes()).hexdigest()==row['sha256'];cmd=['nice','-n','10',str(bin),str(root/'controls/view_controls.xsh'),'--',str(inp)];p=sp.run(cmd,env=env,capture_output=True,timeout=180,preexec_fn=limit); d={'file':row['file'],'status':p.returncode,'stdout':p.stdout.decode(),'stderr':p.stderr.decode()};receipt.write(json.dumps(d,sort_keys=True)+'\n');receipt.flush();print(d,flush=True)
  if p.returncode: break
