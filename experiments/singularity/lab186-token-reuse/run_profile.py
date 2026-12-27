import subprocess as sp,pathlib as P,os,json,hashlib,resource
root=P.Path(__file__).resolve().parent; binary=root.parent/'xsh-release4201fdd5-shared/xsht'; env=dict(os.environ,XSH_PREPARED_CACHE='off'); env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
def limit(): resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
with (root/'evidence/profile-comparison.jsonl').open('w') as receipts:
 for cohort in ('fleet-bytes-cases','projection-data32','schema143-source35'):
  outputs=[]
  for label,mode in [('A1','baseline'),('A2','baseline'),('B1','candidate'),('B2','candidate')]:
   prefix=root/'evidence'/f'{cohort}.{label}.profile'; profile=P.Path(str(prefix)+'.json');cmd=['nice','-n','10',str(binary),'profile','--json',str(profile),'--quiet','measure.xsh','--',str(root/'frozen'/f'{cohort}.json'),'whole'];p=sp.run(cmd,cwd=root/mode,env=env,capture_output=True,timeout=180,preexec_fn=limit);P.Path(str(prefix)+'.stdout').write_bytes(p.stdout);P.Path(str(prefix)+'.stderr').write_bytes(p.stderr);d=json.loads(profile.read_text()); result={'cohort':cohort,'label':label,'status':p.returncode,'complete':d.get('complete'),'completeness':d.get('completeness'),'execution_status':d.get('execution_status'),'sha256':hashlib.sha256(profile.read_bytes()).hexdigest(),'scope':{}}
   for name,file in [('compile','pipeline.xsh'),('execute_mode','pipeline.xsh'),('source_token_view','pipeline.xsh'),('lex_flat','lexer.xsh'),('parse','control_parser.xsh'),('parse_local_tokens','control_parser.xsh')]:
    sites=[s for s in d['sites'] if s['name']==name and s['file']==file];result['scope'][name]={k:sum(s[k] for s in sites) for k in ('calls','alloc_count','alloc_bytes')}
   outputs.append(p.stdout);receipts.write(json.dumps(result,sort_keys=True)+'\n'); receipts.flush(); print(cohort,label,result['scope']['compile'],result['scope']['lex_flat'],result['complete'],flush=True)
   assert p.returncode==0 and d['execution_status']==0 and not p.stderr and d['complete'] and d['completeness']['dropped']==d['completeness']['omitted_path_calls']==0
  assert len(set(outputs))==1
