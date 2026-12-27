import copy,hashlib,importlib.util,json,os,pathlib,subprocess,sys
from collections import Counter
P=pathlib.Path
BINARY='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
PRIOR='ff5b239aaa4c08f09b1a48ad813817582140bbcc1c712d5ce8bf941c60c37d94'
MANIFEST='6cb7c323185ff5ec7b5d26c7936f0be4df826896c1e13f3a7c1ffbf8261c4e09'
PRIOR_CHECKER='0fbab327760a6e35abbdf333e72bbe063740cc9c2f8920d9a900af78721d6c5f'
BANK_CHECKER='8325eed1f83ce52e4a0a83e209fce974a9018757df6d86021996f6c9f92c84cc'
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def get(p,h):
 b=p.read_bytes();assert sha(b)==h,(p,sha(b),h);return b
def load_module(p,h,name):
 get(p,h);spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def run():
 repo,bin,prior,manifest,prior_checker,bank_checker,pin_path,original_export,mut_export,out=map(P,sys.argv[1:11]);out=out.resolve()
 assert sha(bin.read_bytes())==BINARY
 older=json.loads(get(prior,PRIOR)); man=json.loads(get(manifest,MANIFEST))
 prior=load_module(prior_checker,PRIOR_CHECKER,'prior_audit')
 bank=load_module(bank_checker,BANK_CHECKER,'bank_audit')
 pin=json.loads(pin_path.read_bytes())
 # Use exactly source-defined Result extension of unchanged independent checker.
 class ResultChecker:
  @staticmethod
  def verify(p,v):return prior.verify(p,'114-result')
 checker=ResultChecker()
 source={}
 for n,h in pin['source_sha256'].items():
  b=subprocess.check_output(['git','-C',str(repo),'show',pin['commit']+':'+pin['prefix']+n]);assert sha(b)==h
  source[n]=b
 cases=json.loads(source['ci121-result-cases.json']);mutants=json.loads(source['ci121-mutants-result.json'])
 old_cases={r['id']:r for r in older['cases']};old_man={r['id']:r for r in man['cases']};old_mut={r['id']:r for r in older['controls']}
 case_by={r['id']:r for r in cases};mut_by={r['id']:r for r in mutants}
 assert len(cases)==len(case_by)==25 and set(case_by)==set(old_cases)==set(old_man)
 assert len(mutants)==len(mut_by)==24 and set(mut_by)==set(old_mut)
 for id,r in case_by.items():
  old=old_man[id];assert sha(r['source'].encode())==old['sha256']
  for key in ('oracle','reference_status','reference_stdout','reference_error'):assert r[key]==old[key],(id,key)
 for id,r in mut_by.items():
  assert r['program']==old_mut[id]['program'] and r['want']==old_mut[id]['want'] and r['current_expected']==old_mut[id]['current_expected'],id
 old_export=list(map(json.loads,get(original_export,pin['certificate_export_sha256']).splitlines()))
 # The sole writer's check-only receipt may be structured JSONL or explicitly typed frozen JSON map.
 # Pin format separately; no receipt inference or relaxed regex.
 mraw=get(mut_export,pin['mutant_export_sha256'])
 if pin['mutant_format']=='jsonl':
  mr=list(map(json.loads,mraw.splitlines()))
  mactual={r['id']:r[pin['mutant_accept_key']] for r in mr}
 elif pin['mutant_format']=='exact-certificate-controls-text':
  expected=[]
  for r in mutants:
   expected.append(f"{r['id']}: old={str(r['current_expected']).lower()}, certificate={str(r['want']).lower()}")
   if r['id'] in ('unknown-dead','hidden-handler'):expected.append('forged-dead certificate rejected')
  assert mraw==('\n'.join(expected)+'\n').encode(),'actual mutant receipt differs from frozen expected exact text'
  mactual={r['id']:r['want'] for r in mutants}
 elif pin['mutant_format']=='structured-map':
  mactual=json.loads(mraw)
 else:raise AssertionError('unsupported exact mutation receipt format')
 assert set(mactual)==set(mut_by) and all(type(x) is bool for x in mactual.values())
 for id,v in mactual.items():assert v==old_mut[id]['want'],(id,v,old_mut[id]['want'])
 # Immutable prior actual observation after the registered JSON-only repair.
 previous=P(sys.argv[11]).resolve()
 for n,content in source.items():
  expected=content+bank.APPEND.encode() if n=='pipeline.xsh' else content
  assert (previous/n).read_bytes()==expected,n
 assert (previous/'observe.xsh').read_bytes()==bank.EXPORT.encode()
 data=get(previous/'observe.stdout','3c3354994ae2bb7293505c81a4d5e68e260ccbab1d56a25c49ed0544e22b0a1b')
 assert len(data)==186089 and not (previous/'observe.stderr').read_bytes()
 out.mkdir(exist_ok=False)
 (out/'observe.stdout').write_bytes(data);(out/'observe.stderr').write_bytes(b'')
 cp=subprocess.CompletedProcess(args=['immutable prior observation'],returncode=0,stdout=data,stderr=b'')
 rows=list(map(json.loads,cp.stdout.splitlines()));original={r['id']:r for r in old_export};assert len(rows)==len(original)==25 and {r['id'] for r in rows}==set(original)==set(case_by)
 result=[];total=Counter();ct=Counter();cert_bytes=0;layout_bytes=0
 for row in rows:
  id=row['id'];p=row['program'];c=row['certificate']
  assert p==old_cases[id]['program']==original[id]['program'] and c==original[id]['certificate'],id
  if not p['admitted']:
   assert c is None and row['layouts']==[] and p['functions']==[]
   result.append({'id':id,'refused':p['reason']});continue
  row['layouts']=[json.loads(x) for x in row['layouts']]
  why,counts=bank.check(p,c,row['layouts'],checker);assert why is None,(id,why)
  a=checker.verify(p,'114-result');assert json.loads(canonical(a))==old_cases[id]['certificate'],id
  for f,s,l in zip(p['functions'],a['functions'],row['layouts']):
   for i,kind in enumerate(f['slot_types']):
    if kind in ('Result[Int]','TarError.Invalid'):
     assert bank.category(kind)=='aggregates' and l['address'][i]['kind']==kind
     ct['logical_'+kind]+=1
     if i<len(f['params']):ct['arg_'+kind]+=1
   for ins in f['code']:
    if ins['op'] in ('load','store') and f['slot_types'][ins['arg']] in ('Result[Int]','TarError.Invalid'):ct[ins['op']+'_'+f['slot_types'][ins['arg']]]+=1
   ct['checked_exits']+=len(s['checked_exits'])
   for exit in s['checked_exits'].values():ct['checked_nonempty_prefix']+=bool(exit['discarded_prefix'])
  total.update(counts);cert_bytes+=len(canonical(c));layout_bytes+=len(canonical(row['layouts']))
  result.append({'id':id,'counts':counts,'program':p,'certificate':c,'layouts':row['layouts'],'source_sha256':old_man[id]['sha256']})
 receipt={'pin':pin,'observe_sha256':sha(cp.stdout),'observe_bytes':len(cp.stdout),'counts':dict(total),'result_role_counts':dict(ct),'certificate_canonical_bytes':cert_bytes,'layout_canonical_bytes':layout_bytes,'actual_mutant_check_only':mactual,'results':result}
 (out/'result.json').write_bytes(canonical(receipt))
 print({'counts':dict(total),'checked':dict(ct),'mutants':len(mactual),'refusals':sum('refused' in r for r in result),'cert_bytes':cert_bytes,'layout_bytes':layout_bytes})
if __name__=='__main__':run()
