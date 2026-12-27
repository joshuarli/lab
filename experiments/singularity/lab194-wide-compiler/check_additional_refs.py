import json,pathlib as P,subprocess as sp,os,re
r=P.Path(__file__).resolve().parent;b=r.parent/'xsh-release4201fdd5-shared';sub=r/'owned-fixture';sub.mkdir(exist_ok=True);case=sub/'case.xsh';rows=json.load(open(r/'frozen/additional-controls.json'))
with (r/'evidence/additional-reference.jsonl').open('w') as f:
 for c in rows:
  case.write_text(c['source']); tool='xsht' if c['oracle']=='refuse' else 'xsh'; args=['check'] if tool=='xsht' else []
  for route in ('default','forced'):
   e=dict(os.environ,XSH_PREPARED_CACHE='off');e.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
   if route=='forced':e['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
   p=sp.run([str(b/tool),*args,str(case)],env=e,capture_output=True,timeout=10);out=p.stdout.decode();err=p.stderr.decode();ok=(p.returncode==0 and out==c['reference_stdout'] and not err) if c['oracle'] in ('success','hold') else (p.returncode!=0 and c['reference_error'] in err) if c['oracle']=='runtime' else (p.returncode==2)
   f.write(json.dumps(dict(id=c['id'],route=route,oracle=c['oracle'],status=p.returncode,stdout=out,stderr=err,matched=ok),ensure_ascii=False)+'\n')
   if not ok:print(c['id'],route,c['oracle'],p.returncode,out,err.splitlines()[:2],flush=True)
