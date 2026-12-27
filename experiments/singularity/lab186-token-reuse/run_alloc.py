import csv, subprocess as sp, pathlib as P, os, hashlib, time, json, resource
root=P.Path(__file__).resolve().parent
bin=root.parent/'xsh-release4201fdd5-shared/xsht'; env=dict(os.environ,XSH_PREPARED_CACHE='off');env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
def limit(): resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
assert sp.run(['sha256sum','-c','evidence/allocation-manifest.sha256'],cwd=root).returncode==0
with (root/'evidence/allocation-comparison.jsonl').open('w') as receipt:
 for cohort in ('fleet-bytes-cases','projection-data32','schema143-source35'):
  for workload in ('compile','whole'):
   out=[]; all_data=[]
   for label,mode in [('A1','baseline'),('A2','baseline'),('B1','candidate'),('B2','candidate')]:
    prefix=root/'evidence'/f'{cohort}.{workload}.{label}'; stats=P.Path(str(prefix)+'.json'); cmd=['nice','-n','10',str(bin),'runtime-stats','--json',str(stats),str(root/mode/'measure.xsh'),'--',str(root/'frozen'/f'{cohort}.json'),workload]; start=time.monotonic(); p=sp.run(cmd,env=env,capture_output=True,timeout=180,preexec_fn=limit); elapsed=time.monotonic()-start
    P.Path(str(prefix)+'.stdout').write_bytes(p.stdout);P.Path(str(prefix)+'.stderr').write_bytes(p.stderr); data=json.loads(stats.read_text())
    assert p.returncode==0 and data['status']==0 and data['tracking_active'] and not p.stderr,(p.returncode,p.stderr)
    out.append(p.stdout); all_data.append(data['execution']); receipt.write(json.dumps({'cohort':cohort,'workload':workload,'label':label,'status':p.returncode,'command':cmd,'seconds':round(elapsed,3),'stdout':p.stdout.decode(),'execution':data['execution']},sort_keys=True)+'\n');receipt.flush()
   assert len(set(out))==1
   for metric in ('alloc_count','alloc_bytes','peak_bytes'):
    a1,a2,b1,b2=[d[metric] for d in all_data]; print(cohort,workload,metric,a1,a2,b1,b2,round(100*(b1/a1-1),3),flush=True)
