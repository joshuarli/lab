import copy,hashlib,importlib.util,json,os,pathlib,subprocess,sys
from collections import Counter
P=pathlib.Path
PIN='f338acd7917e131d843366fc9eb0bf2535b936c2'
XSH='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
BASE='lab/singularity/convergence/'
DIGESTS={
 'pipeline.xsh':'065082909231fed15fbba6943151fe26236f63ce7c59678c6c83650403a7297c',
 'lexer.xsh':'921ade11e774b353dbc5f324604aa7d8204d09418e5b5b910d8bf2662b3a16c0',
 'numeric.xsh':'1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343',
 'parser.xsh':'55dff6ddec069b97e1804aee4284bb7765283ea9557dfac624c034d98520ff37',
 'control_parser.xsh':'efb6897e5270356ba40219578bec28256a07faa2d2b525f0757f61744cfb151f',
 'function_parser.xsh':'a2d1255185ae00b01b5439ec3ed814db46bd801415697ad4f7039c72a0253989',
 'ci116-cases.json':'dc36063e8b0dbb778833232f028d57f631f27e86557e09eccbfd7acbe81e4903',
}
APPEND='\n## Observation-only export: private immutable bank mapping serialized, no execution.\nexport pure audit_slot_layout_json(fn: Compiled) -> Result[Str, Error] { json.encode(slot_layout(fn)) }\n'
EXPORT='''use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
type Receipt = {id: Str, program: pipeline.Program, certificate: pipeline.InitCertificate?, layouts: List[Str]}
for case in json.read(fp"{args[0]}")?.require(List[Case])? {
  let program = pipeline.compile(case.source)
  let certificate = pipeline.generate_init(program)
  var layouts: List[Str] = []
  if let cert = certificate {
    assert pipeline.verify_init(program, cert)
    for fn in program.functions { layouts += [pipeline.audit_slot_layout_json(fn)?] }
  }
  print ${json.encode(Receipt(id: case.id, program: program, certificate: certificate, layouts: layouts))?}
}
'''
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def get(p,h):
 b=p.read_bytes();assert sha(b)==h,(p,sha(b));return b
def category(k):return 'ints' if k=='Int' else 'bools' if k=='Bool' else 'aggregates'
def check(p,c,layouts,checker):
 a=checker.verify(p,'103-collections')
 if not a['accepted']:return 'independent typed/init: '+a['reason'],None
 fs=a['functions']
 if not isinstance(c,dict) or set(c)!={'functions'} or not isinstance(c['functions'],list) or len(c['functions'])!=len(fs):return 'certificate function shape',None
 if not isinstance(layouts,list) or len(layouts)!=len(fs):return 'layout function count',None
 counts=Counter()
 for fi,(fun,cert,layout) in enumerate(zip(fs,c['functions'],layouts)):
  f=p['functions'][fi];n=f['slots'];tags=f['slot_types']; states=fun['states']
  if not isinstance(layout,dict) or set(layout)!={'address','ints','bools','aggregates'}:return f'layout shape {fi}',None
  sizes=Counter(category(k) for k in tags)
  if any(type(layout[k]) is not int or layout[k]!=sizes[k] for k in ('ints','bools','aggregates')):return f'bank count {fi}',None
  if not isinstance(layout['address'],list) or len(layout['address'])!=n:return f'logical address count {fi}',None
  # Independently derive expected column by prior same-bank logical slots.
  expected=[{'kind':k,'column':sum(category(x)==category(k) for x in tags[:j])} for j,k in enumerate(tags)]
  observed=layout['address']
  for j,(g,w) in enumerate(zip(observed,expected)):
   if not isinstance(g,dict) or set(g)!={'kind','column'} or type(g['column']) is not int or g!=w:return f'bank address {fi}:{j}',None
  if len({(category(x['kind']),x['column']) for x in observed})!=n:return f'bank alias {fi}',None
  for k in ('ints','bools','aggregates'):
   if sorted(x['column'] for x in observed if category(x['kind'])==k)!=list(range(sizes[k])):return f'bank bijection {fi}:{k}',None
   counts['logical_'+k]+=sizes[k]
  if not isinstance(cert,list) or len(cert)!=len(states):return f'PC count {fi}',None
  for pc,(row,state,ins) in enumerate(zip(cert,states,f['code'])):
   if not isinstance(row,dict) or set(row)!={'reached','initialized'} or row['reached'] is not True:return f'certificate reach {fi}:{pc}',None
   bits=row['initialized']
   if not isinstance(bits,list) or len(bits)!=n or not all(type(x) is bool for x in bits):return f'certificate slot vector {fi}:{pc}',None
   if [i for i,b in enumerate(bits) if b]!=state['init']:return f'certificate init {fi}:{pc}',None
   counts['init_bits']+=n;counts['init_true']+=sum(bits);counts['pcs']+=1
   if ins['op'] in ('load','store'):
    j=ins['arg'];ad=observed[j]
    if ad['kind']!=tags[j] or not 0<=ad['column']<layout[category(tags[j])]:return f'access bank {fi}:{pc}',None
    if ins['op']=='store' and state['stack'][-1:]!=[tags[j]]:return f'store type {fi}:{pc}',None
    if ins['op']=='load' and j not in state['init']:return f'load init {fi}:{pc}',None
    counts[ins['op']+'_'+category(tags[j])]+=1
   if ins['op']=='call':
    target=p['functions'][ins['arg']]
    if any(target['slot_types'][j]!=k for j,k in enumerate(target['params'])):return f'callee prefix {fi}:{pc}',None
    counts['calls']+=1
  for j,k in enumerate(f['params']):
   if observed[j]['kind']!=k:return f'argument bank {fi}:{j}',None
   counts['args_'+category(k)]+=1
  counts['functions']+=1;counts['edges']+=fun['edges'];counts['backedges']+=fun['backedges']
 return None,dict(counts)
def bundle(row,source_sha):
 return {'schema':'LAB125-audit-1','compiler':PIN,'source_sha256':source_sha,'program_sha256':sha(canonical(row['program'])),'certificate_sha256':sha(canonical(row['certificate'])),'layouts_sha256':sha(canonical(row['layouts'])),'program':row['program'],'certificate':row['certificate'],'layouts':row['layouts']}
def external(b,expected_source,expected_program,checker):
 if b.get('schema')!='LAB125-audit-1' or b.get('compiler')!=PIN:return 'schema/compiler binding'
 if b.get('source_sha256')!=expected_source:return 'source binding'
 if b.get('program_sha256')!=expected_program or sha(canonical(b['program']))!=expected_program:return 'program binding'
 for field in ('certificate','layouts'):
  if b.get(field+'_sha256')!=sha(canonical(b[field])):return field+' binding'
 return check(b['program'],b['certificate'],b['layouts'],checker)[0]
def run():
 repo,bin,old,oldman,export,prior,out=map(P,sys.argv[1:8]);out=out.resolve()
 assert sha(bin.read_bytes())==XSH
 get(prior,'0fbab327760a6e35abbdf333e72bbe063740cc9c2f8920d9a900af78721d6c5f')
 spec=importlib.util.spec_from_file_location('prior_audit',prior);checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
 original=json.loads(get(old,'b6f24487f97f2062c739e01580263ef2c418992ccc6db70321071fb0c4292c9a'))
 manifest=json.loads(get(oldman,'77c9b1e978757b294d94c3a15ff941d46464512a8053d1e9dcae58b7067cb821'))
 prior_rows=list(map(json.loads,get(export,'1730f0877ee199cc57f7b8a11515047b5caa5ec7d281b54b8537956f2b702159').splitlines()))
 old_rows={v+'/'+c['id']:(v,c) for v,r in original.items() for c in r['cases']}
 old_fixtures={v+'/'+c['id']:c for v,r in manifest.items() for c in r['cases']}
 source={}
 for n,h in DIGESTS.items():
  b=subprocess.check_output(['git','-C',str(repo),'show',PIN+':'+BASE+n]);assert sha(b)==h
  source[n]=b
 cases=json.loads(source['ci116-cases.json']);case_by={r['id']:r for r in cases}
 assert len(cases)==len(case_by)==35 and set(case_by)==set(old_rows)
 for r in cases:
  assert sha(r['source'].encode())==old_fixtures[r['id']]['sha256']
  assert r['oracle']=={'success':'success','runtime':'runtime','budget':'budget','static-refuse':'refuse','scope-refuse':'refuse'}[old_fixtures[r['id']]['kind']]
 out.mkdir(exist_ok=False)
 for n,b in source.items():(out/n).write_bytes(b)
 assert (out/'pipeline.xsh').read_bytes()==source['pipeline.xsh']
 (out/'pipeline.xsh').write_bytes(source['pipeline.xsh']+APPEND.encode())
 (out/'observe.xsh').write_text(EXPORT)
 env={**os.environ,'XSH_PREPARED_CACHE':'off','XSH_MODULE_PATH':str(out)}
 env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
 cp=subprocess.run(['nice','-n','10',str(bin.resolve()),'observe.xsh','--','ci116-cases.json'],cwd=out,env=env,capture_output=True,timeout=90)
 (out/'observe.stdout').write_bytes(cp.stdout);(out/'observe.stderr').write_bytes(cp.stderr)
 assert cp.returncode==0 and not cp.stderr,(cp.returncode,cp.stderr)
 rows=list(map(json.loads,cp.stdout.splitlines()));assert len(rows)==35 and len(prior_rows)==35
 prior_by={r['id']:r for r in prior_rows};assert set(prior_by)==set(case_by)=={r['id'] for r in rows}
 result=[];bundles=[];total=Counter();cert_bytes=0;layout_bytes=0
 for row in rows:
  id=row['id'];p=row['program'];c=row['certificate'];v,prev=old_rows[id];orig=copy.deepcopy(prev['program'])
  if v=='89-control':
   for f in orig['functions']:
    for i in f['code']:i['data']=[]
  assert p==orig==prior_by[id]['program'] and c==prior_by[id]['certificate'],id
  if not p['admitted']:
   assert c is None and row['layouts']==[] and p['functions']==[]
   result.append({'id':id,'refused':p['reason']});continue
  row['layouts']=[json.loads(x) for x in row['layouts']]
  why,counts=check(p,c,row['layouts'],checker);assert why is None,(id,why)
  source_sha=sha(case_by[id]['source'].encode());b=bundle(row,source_sha)
  assert external(b,source_sha,b['program_sha256'],checker) is None
  total.update(counts);cert_bytes+=len(canonical(c));layout_bytes+=len(canonical(row['layouts']))
  result.append({'id':id,'counts':counts,'bundle':b})
  if any(f['slots']>=2 and len(f['params'])>0 for f in p['functions']):bundles.append((id,b))
 # Actual selected valid bundle >1 logical slot, then check-only perturbations.
 id,b=next((id,b) for id,b in bundles if any(f['slots']>=2 and len({category(k) for k in f['slot_types']})>=2 for f in b['program']['functions']))
 fi=next(i for i,f in enumerate(b['program']['functions']) if f['slots']>=2 and len({category(k) for k in f['slot_types']})>=2)
 other=next((i for i,f in enumerate(b['program']['functions']) if f['slots']>=2 and len({category(k) for k in f['slot_types']})<f['slots']),None)
 # Each mutation retains source identity. Where needed recompute field digest to force checking beyond binding.
 controls=[]
 def mutated(name,fn,rebind=(),expected_program=None,source=None):
  z=copy.deepcopy(b);fn(z)
  for field in rebind:z[field+'_sha256']=sha(canonical(z[field]))
  why=external(z,source or b['source_sha256'],expected_program or b['program_sha256'],checker)
  assert why is not None,name;controls.append({'id':name,'actual_target':id,'rejected':why})
 mutated('wrong-schema',lambda z:z.__setitem__('schema','LAB125-audit-0'))
 mutated('stale-compiler',lambda z:z.__setitem__('compiler','0'*40))
 mutated('wrong-source',lambda z:z.__setitem__('source_sha256','0'*64))
 mutated('wrong-program-digest',lambda z:z.__setitem__('program_sha256','0'*64))
 mutated('stale-certificate-digest',lambda z:z['certificate']['functions'][0][0].__setitem__('reached',False))
 mutated('false-reach-rebound',lambda z:z['certificate']['functions'][0][0].__setitem__('reached',False),('certificate',))
 mutated('wrong-bank-kind',lambda z:z['layouts'][fi]['address'][0].__setitem__('kind','Bool' if z['layouts'][fi]['address'][0]['kind']!='Bool' else 'Int'),('layouts',))
 mutated('bank-column-oob',lambda z:z['layouts'][fi]['address'][0].__setitem__('column',9999),('layouts',))
 mutated('bank-count',lambda z:z['layouts'][fi].__setitem__('ints',z['layouts'][fi]['ints']+1),('layouts',))
 if other is not None:
  same=next((i,j) for i,x in enumerate(b['layouts'][other]['address']) for j,y in enumerate(b['layouts'][other]['address']) if i<j and category(x['kind'])==category(y['kind']))
  mutated('alias-column',lambda z:z['layouts'][other]['address'][same[1]].__setitem__('column',z['layouts'][other]['address'][same[0]]['column']),('layouts',))
 else:raise AssertionError('no actual alias-capable bank')
 # Stale program with same shape: exact valid instruction immediate changed while old digest/cert retained.
 ff,pc=next((i,j) for i,f in enumerate(b['program']['functions']) for j,x in enumerate(f['code']) if x['op']=='int')
 mutated('stale-same-shape-code',lambda z:z['program']['functions'][ff]['code'][pc].__setitem__('arg',123))
 # Rebound malformed actual logical slot access, independent check rejects despite fresh digest.
 ff,pc=next((i,j) for i,f in enumerate(b['program']['functions']) for j,x in enumerate(f['code']) if x['op'] in ('load','store'))
 z=copy.deepcopy(b);z['program']['functions'][ff]['code'][pc]['arg']=9999;z['program_sha256']=sha(canonical(z['program']))
 why=external(z,b['source_sha256'],z['program_sha256'],checker);assert why;controls.append({'id':'bad-logical-slot-rebound','actual_target':id,'rejected':why})
 # Fake reachable certificate for a wholly structural dead opcode, explicit check-only synthetic.
 bad={'admitted':True,'reason':'','functions':[{'name':'main','params':[],'return_type':'Int','slots':0,'slot_types':[],'code':[{'op':'jump','arg':2,'data':[]},{'op':'int','arg':99,'data':[]},{'op':'int','arg':1,'data':[]},{'op':'return','arg':0,'data':[]}]}]}
 fake={'functions':[[{'reached':True,'initialized':[]} for _ in range(4)]]}
 z=bundle({'program':bad,'certificate':fake,'layouts':[{'address':[],'ints':0,'bools':0,'aggregates':0}]},'f'*64)
 why=external(z,'f'*64,z['program_sha256'],checker);assert why and 'unreachable' in why;controls.append({'id':'fake-reachable-dead-pc','actual_target':'synthetic-check-only','rejected':why})
 receipt={'source_commit':PIN,'source_sha256':DIGESTS,'append_sha256':sha(APPEND.encode()),'observable_pipeline_sha256':sha((out/'pipeline.xsh').read_bytes()),'raw_stdout_sha256':sha(cp.stdout),'raw_stdout_bytes':len(cp.stdout),'original_export_sha256':sha(export.read_bytes()),'counts':dict(total),'certificate_canonical_bytes':cert_bytes,'layout_canonical_bytes':layout_bytes,'results':result,'controls':controls}
 (out/'result.json').write_bytes(canonical(receipt))
 print({'counts':dict(total),'certificate_bytes':cert_bytes,'layout_bytes':layout_bytes,'controls':len(controls),'refusals':sum('refused' in r for r in result)})
if __name__=='__main__':run()
