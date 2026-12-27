import pathlib as P,json,subprocess as S,os,resource
r=P.Path(__file__).resolve().parent; pins=r.parent/'xsh-release4201fdd5-shared'
def limit():resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
for group in ('family','features'):
 cases=json.load(open(r/'frozen'/f'{group}.json'))
 with open(r/'evidence'/f'{group}-reference.jsonl','w') as o:
  for i,c in enumerate(cases):
   src=r/'cases'/f'{group}-{i:03}.xsh'; src.write_text(c['source'])
   for route in ('default','forced'):
    env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
    if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    check=S.run([str(pins/'xsht'),'check',str(src)],env=env,capture_output=True,text=True,timeout=15,preexec_fn=limit)
    record=dict(id=c['id'],route=route,oracle=c['oracle'],check_rc=check.returncode,check_stdout=check.stdout,check_stderr=check.stderr,expected=c['expected'])
    if check.returncode==0 and c['oracle'] in ('success','runtime'):
     p=S.run([str(pins/'xsh'),str(src)],env=env,capture_output=True,text=True,timeout=15,preexec_fn=limit)
     record.update(rc=p.returncode,stdout=p.stdout,stderr=p.stderr)
    o.write(json.dumps(record,ensure_ascii=False)+'\n');o.flush()
    print(group,i,c['id'],route,check.returncode,record.get('rc'),flush=True)
