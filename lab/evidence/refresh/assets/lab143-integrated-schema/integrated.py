"""Independent companion audit for exact generalized convergence candidate."""
import json,hashlib,importlib.util,os,pathlib,subprocess,sys
from collections import Counter
P=pathlib.Path
XSH='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
BASE='lab/singularity/convergence/'
PRIOR='e6b630a512b0f161279ec1350d4480748b72d2b228a739f0cc349b56835f5280'
CASE_HASH='8a1d6f526ab9bc842b42f9f244f08e0895338da85ceee6938d5e0e36b821dd04'
MUT_HASH='d28e949f113a72f71e0d12d4d159fb4f585f3045a37541c7e157a9e9a308501f'
AUDIT_HASH='9b3e01bf558af53ccebd02807d98ff911a0d4f553167c57df9d71fe449009cd0'
BANK_HASH='8325eed1f83ce52e4a0a83e209fce974a9018757df6d86021996f6c9f92c84cc'
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def get(p,h):
 b=p.read_bytes();assert sha(b)==h,(p,sha(b),h);return b
def module(p,h,name):
 get(p,h);sp=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def run():
 repo,bin,prior,cohort,mutants,audit_path,bank_path,pin_path,owner_export,owner_mut,out=map(P,sys.argv[1:12]);out=out.resolve();assert sha(bin.read_bytes())==XSH
 old=json.loads(get(prior,PRIOR)); frozen=json.loads(get(cohort,CASE_HASH)); check_controls=json.loads(get(mutants,MUT_HASH))
 audit=module(audit_path,AUDIT_HASH,'schema_audit');bank=module(bank_path,BANK_HASH,'bank_audit')
 class Checker:
  @staticmethod
  def verify(p,v):return audit.verify(p)
 checker=Checker();pin=json.loads(pin_path.read_bytes())
 sources={}
 for n,h in pin['source_sha256'].items():
  b=subprocess.check_output(['git','-C',str(repo),'show',pin['commit']+':'+BASE+n]);assert sha(b)==h
  sources[n]=b
 candidate_cases=json.loads(sources[pin['case_file']]); candidate_muts=json.loads(sources[pin['mutation_file']])
 prior_cases={r['id']:r for r in frozen}; prior_programs={r['id']:r for r in old['cases']}
 assert len(candidate_cases)==len(prior_cases)==35 and {r['id'] for r in candidate_cases}==set(prior_cases)
 for r in candidate_cases:
  prev=prior_cases[r['id']]
  assert all(r[k]==prev[k] for k in ('source','oracle','reference_status','reference_stdout','reference_error'))
  assert sha(r['source'].encode())==prev['source_sha256']
  if 'source_sha256' in r:assert r['source_sha256']==prev['source_sha256']
 assert candidate_muts==check_controls,'exact mutant fixture drift'
 # Exact actual check-only receipt grammar, no permissive parser, no runtime.
 mraw=get(owner_mut,pin['mutant_stdout_sha256']); lines=[]
 for r in candidate_muts:
  lines.append(f"{r['id']}: old={str(r['current_expected']).lower()}, certificate={str(r['want']).lower()}")
  if r['id'] in pin['forged_marker_ids']:lines.append(pin['forged_marker'])
 assert mraw==('\n'.join(lines)+'\n').encode(),'owner check-only text does not match exact prereg'
 check_rows={r['id']:r['want'] for r in candidate_muts}
 for r in candidate_muts:assert audit.verify(r['program'])['accepted']==r['want']
 # Actual pinned writer export from original unmodified source.
 raw=get(owner_export,pin['certificate_stdout_sha256']); owner={r['id']:r for r in map(json.loads,raw.splitlines())}
 assert len(owner)==35 and set(owner)==set(prior_cases)
 # Same exact qualified observation appendix and exported value only.
 out.mkdir(exist_ok=False)
 for n,b in sources.items():(out/n).write_bytes(b)
 (out/'pipeline.xsh').write_bytes(sources['pipeline.xsh']+bank.APPEND.encode())
 # Case schema retains original pinned source hashes if present. Receipt fields unchanged.
 OBS=bank.EXPORT
 if 'source_sha256' in candidate_cases[0]:
  OBS=OBS.replace('reference_error: Str}', 'reference_error: Str, source_sha256: Str}')
 (out/'observe.xsh').write_text(OBS)
 env={**os.environ,'XSH_PREPARED_CACHE':'off','XSH_MODULE_PATH':str(out)};env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
 cp=subprocess.run(['nice','-n','10',str(bin),'observe.xsh','--',pin['case_file']],cwd=out,env=env,capture_output=True,timeout=90)
 (out/'observe.stdout').write_bytes(cp.stdout);(out/'observe.stderr').write_bytes(cp.stderr);assert cp.returncode==0 and not cp.stderr
 rows=list(map(json.loads,cp.stdout.splitlines()));assert len(rows)==35 and {r['id'] for r in rows}==set(prior_cases)
 result=[];total=Counter();role=Counter();cb=lb=0
 for row in rows:
  id=row['id'];p=row['program'];c=row['certificate'];prev=prior_programs[id]
  assert p==prev['program']==owner[id]['program'] and c==owner[id]['certificate'],(id,'actual compiler identity changed')
  if not p['admitted']:
   assert c is None and row['layouts']==[] and p['functions']==[] and p['schemas']==[] and p['observer']==''
   result.append({'id':id,'refused':p['reason']});continue
  row['layouts']=[json.loads(x) for x in row['layouts']]
  why,counts=bank.check(p,c,row['layouts'],checker);assert why is None,(id,why)
  a=audit.verify(p);assert json.loads(canonical(a))==prev['certificate'],id
  role['ordered_schema_rows']+=len(p['schemas']);role['observer_entries']+=bool(p['observer'])
  for f,cert,layout in zip(p['functions'],a['functions'],row['layouts']):
   role.update({k:v for k,v in cert['ops'].items() if k in ('record-build','record-field','variant-build','text','result-ok','result-err','result-try')})
   role['checked_exits']+=len(cert['checked_exits'])
   role['nonempty_prefix_checked_exits']+=sum(bool(x['discarded_prefix']) for x in cert['checked_exits'].values())
   for j,k in enumerate(f['slot_types']):
    if bank.category(k)=='aggregates':role['aggregate_kind:'+k]+=1
  total.update(counts);cb+=len(canonical(c));lb+=len(canonical(row['layouts']))
  result.append({'id':id,'source_sha256':prior_cases[id]['source_sha256'],'program':p,'certificate':c,'layouts':row['layouts'],'counts':counts})
 receipt={'pin':pin,'obs_sha256':sha(cp.stdout),'obs_bytes':len(cp.stdout),'counts':dict(total),'roles':dict(role),'certificate_canonical_bytes':cb,'layout_canonical_bytes':lb,'check_only':check_rows,'results':result}
 (out/'result.json').write_bytes(canonical(receipt))
 print({'counts':dict(total),'roles':dict(role),'controls':len(check_rows),'refusals':sum('refused' in r for r in result),'cert_bytes':cb,'layout_bytes':lb})
if __name__=='__main__':run()
