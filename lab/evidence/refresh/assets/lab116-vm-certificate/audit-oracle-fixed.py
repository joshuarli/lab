import base64, copy, gzip, hashlib, json, os, pathlib, subprocess, sys
from collections import deque, Counter
from dataclasses import dataclass
P=pathlib.Path
PIN='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
FILES=['pipeline.xsh','lexer.xsh','numeric.xsh','parser.xsh','control_parser.xsh','function_parser.xsh']
VERSIONS={
 '89-control': ['euclid','sum-conditional','nested-loops','zero-loop','shadow-branch','shadow-init','both-arms-return','condition-call','branch-chosen-error','budget-loop','leaked-local','wrong-while-type'],
 '95-bytes': ['lead-0','whole-scan','alias-rebind','present-zero-lazy','absent-lazy-overflow','negative-index-fallback','byte-len','wrong-byte-index','wrong-fallback'],
 '103-collections': ['bitlen-0','add-8-8','sub-8-0','alias-index','record-field-alias','append-alias','field-projection','literal-negative-read','positive-oob-index','descending-range','range-bound-once','zero-range','wrong-record-field','unsupported-record'],
}
EXPORT='''use pipeline
type Case = {id: Str, source: Str}
type Receipt = {id: Str, program: pipeline.Program, verified: Bool}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let program = pipeline.compile(case.source)
  print ${json.encode(Receipt(id: case.id, program: program, verified: pipeline.verify_program(program)))?}
}
'''
VERIFY='''use pipeline
type Case = {id: Str, program: pipeline.Program}
type Receipt = {id: Str, verified: Bool}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  print ${json.encode(Receipt(id: case.id, verified: pipeline.verify_program(case.program)))?}
}
'''
def sha(b): return hashlib.sha256(b).hexdigest()
def js(x): return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def write(path,x): path.write_bytes(js(x))
def fixtures(src, version):
 f=src/'fixtures.json'
 b=f.read_bytes() if version=='89-control' else gzip.decompress(base64.b64decode((src/'fixtures.json.gz.b64').read_bytes()))
 rows={r['id']:r for r in json.loads(b)}
 out=[rows[k] for k in VERSIONS[version]]
 for r in out: assert sha(r['source'].encode())==r['sha256']
 return out
def manifest(root):
 return {v:{'sources':{f:sha((root/('singularity-lab'+v)/f).read_bytes()) for f in FILES},
 'cases':[{k:r[k] for k in ('id','sha256','kind')} for r in fixtures(root/('singularity-lab'+v),v)]} for v in VERSIONS}
class Reject(Exception): pass
def require(ok,msg):
 if not ok: raise Reject(msg)
def integer(x): return type(x) is int and -(2**63)<=x<2**63
BASE={'int','bool','load','store','+','/','<','not','jump','jump-false-pop','return'}
SCALAR=BASE|{'and-skip','or-skip','neg','==','!=','-','*','%','<=','>','>=','call'}
BYTE={'bytes','byte-len','byte-at','fallback-skip'}
COLL={'list-build','list-len','list-index','list-index-end','list-set','list-concat','wide-record','field-value','field-overflow','range-step'}
BRANCH={'jump','jump-false-pop','and-skip','or-skip','fallback-skip'}
def verify(p, version):
 cert=[]
 try:
  require(p['admitted'] is True and p['reason']=='','not admitted')
  fs=p['functions']; require(0<len(fs)<=16,'function count')
  kinds={'Int','Bool'}; ops=set(SCALAR)
  returns=set(kinds)
  if version!='89-control': kinds|={'Bytes','OptionalInt'};ops|=BYTE
  if version=='103-collections': kinds|={'List[Int]','WideSum'};returns|={'List[Int]','WideSum'};ops|=COLL
  require(fs[-1]['name']=='main' and fs[-1]['params']==[],'main entry ABI')
  require(len({f['name'] for f in fs})==len(fs),'duplicate functions')
  for fi,f in enumerate(fs):
   n=len(f['code']); kindsf=f['slot_types']; args=f['params']; ret=f['return_type']
   require(n>0 and integer(f['slots']) and f['slots']==len(kindsf),'slot count')
   require(kindsf[:len(args)]==args and len(args)<=len(kindsf),'parameter prefix')
   require(all(t in kinds for t in kindsf) and set(args)<=kinds-{'OptionalInt'} and ret in returns,'declared type')
   for pc,r in enumerate(f['code']):
    op=r['op']; arg=r['arg']; payload=r.get('data',[])
    require(set(r)==({'op','arg'} if version=='89-control' else {'op','arg','data'}),'instruction shape')
    require(op in ops,f'unsupported opcode: {op} at {fi}:{pc}')
    require(integer(arg) and isinstance(payload,list),'instruction encoding')
    if op in BRANCH: require(0<=pc+arg<n,f'branch target {fi}:{pc}')
    if op in {'load','store'}: require(0<=arg<len(kindsf),f'slot index {fi}:{pc}')
    if op=='call': require(0<=arg<fi,f'call target {fi}:{pc}')
    if op=='bool': require(arg in (0,1),'bool encoding')
    if op=='bytes': require(len(payload)<=1024 and all(integer(v) and 0<=v<=255 for v in payload),'byte payload')
    else: require(payload==[],'unexpected payload')
    if op=='list-build': require(0<=arg<=1024,'list operand count')
    if op not in BRANCH|{'load','store','call','int','bool','list-build'}: require(arg==0,'unused argument')
   # Worklist greatest conservative init at first incoming edge, shrinking at joins.
   states={0:((),frozenset(range(len(args))))}; q=deque([0]); edges={}; saw=False
   while q:
    pc=q.popleft(); s,init=states[pc]; op=f['code'][pc]['op']; arg=f['code'][pc]['arg']
    def pop(*ts):
     k=len(ts);require(len(s)>=k and (not k or s[-k:]==ts),f'typed operand {fi}:{pc} {op}')
     return s[:-k] if k else s
    def unary(a,b): return pop(a)+(b,)
    def binary(a,b,c): return pop(a,b)+(c,)
    post=init
    if op=='int': out=s+('Int',)
    elif op=='bool': out=s+('Bool',)
    elif op=='load':
     require(arg in init,f'uninitialized load {fi}:{pc} slot {arg}')
     out=s+(kindsf[arg],)
    elif op=='store': out=pop(kindsf[arg]);post=init|{arg}
    elif op in {'+','-','*','/','%','range-step'}: out=binary('Int','Int','Int')
    elif op in {'<','<=','>','>='}: out=binary('Int','Int','Bool')
    elif op in {'==','!='}:
     require(len(s)>=2 and s[-2]==s[-1] and s[-1] in ('Int','Bool'),f'comparison {fi}:{pc}')
     out=s[:-2]+('Bool',)
    elif op=='neg': out=unary('Int','Int')
    elif op=='not': out=unary('Bool','Bool')
    elif op=='bytes': out=s+('Bytes',)
    elif op=='byte-len': out=unary('Bytes','Int')
    elif op=='byte-at': out=binary('Bytes','Int','OptionalInt')
    elif op=='list-build': out=pop(*(['Int']*arg))+('List[Int]',)
    elif op=='list-len': out=unary('List[Int]','Int')
    elif op in {'list-index','list-index-end'}: out=binary('List[Int]','Int','Int')
    elif op=='list-set': out=pop('List[Int]','Int','Int')+('List[Int]',)
    elif op=='list-concat': out=binary('List[Int]','List[Int]','List[Int]')
    elif op=='wide-record': out=binary('List[Int]','Bool','WideSum')
    elif op=='field-value': out=unary('WideSum','List[Int]')
    elif op=='field-overflow': out=unary('WideSum','Bool')
    elif op=='call': out=pop(*fs[arg]['params'])+(fs[arg]['return_type'],)
    elif op=='return':
     require(s==(ret,),f'return signature {fi}:{pc}');saw=True;edges[pc]=[];continue
    elif op=='jump': out=s
    elif op in {'and-skip','or-skip','jump-false-pop'}: out=pop('Bool')
    elif op=='fallback-skip': out=pop('OptionalInt')
    else: raise Reject('unhandled opcode '+op)
    if op=='jump': succ=[(pc+arg,out)]
    elif op=='jump-false-pop': succ=[(pc+arg,out),(pc+1,out)]
    elif op in {'and-skip','or-skip'}: succ=[(pc+arg,s),(pc+1,out)]
    elif op=='fallback-skip': succ=[(pc+arg,out+('Int',)),(pc+1,out)]
    else: succ=[(pc+1,out)]
    edges[pc]=[(dst,stack,post) for dst,stack in succ]
    for dst,stack in succ:
     require(0<=dst<n,f'fallthrough {fi}:{pc}')
     if dst not in states: states[dst]=(stack,post);q.append(dst)
     else:
      olds,oldi=states[dst];require(olds==stack,f'stack join {fi}:{dst}')
      new=oldi&post
      if new!=oldi: states[dst]=(stack,new);q.append(dst)
   require(saw,'no return')
   require(len(states)==n,f'unreachable PCs {fi}: {sorted(set(range(n))-set(states))}')
   # Independently recheck final finite certificate obligations at each edge.
   require(states[0][0]==() and states[0][1]<=frozenset(range(len(args))),'entry facts')
   for pc,(s,ii) in states.items():
    require(ii<=frozenset(range(len(kindsf))),'init bounds')
    if f['code'][pc]['op']=='load': require(f['code'][pc]['arg'] in ii,'load fact')
    for dest,types,post in edges[pc]:
     require(states[dest][0]==types and states[dest][1]<=post,'inductive edge fact')
   cert.append({'name':f['name'],'states':[{'stack':list(states[i][0]),'init':sorted(states[i][1])} for i in range(n)],'edges':sum(map(len,edges.values())),
    'backedges':sum(dst<=pc for pc,es in edges.items() for dst,_,_ in es),
    'base_only':all(r['op'] in BASE for r in f['code']) and set(kindsf+[ret])<={'Int','Bool'},
    'ops':dict(Counter(r['op'] for r in f['code']))})
  return {'accepted':True,'functions':cert}
 except Reject as e: return {'accepted':False,'reason':str(e),'functions':cert}
def mutations(version):
 def ins(op,arg=0,data=[]):
  r={'op':op,'arg':arg}
  if version!='89-control':r['data']=data
  return r
 def fn(name,code,slots=[],params=[],ret='Bool'):
  return {'name':name,'params':params,'return_type':ret,'slots':len(slots),'slot_types':slots,'code':[ins(*r) for r in code]}
 def main(code,slots=[],params=[],ret='Bool'):return fn('main',code,slots,params,ret)
 cases=[]
 def case(id,fs,want,current):cases.append({'id':id,'program':{'admitted':True,'reason':'','functions':fs},'want':want,'current_expected':current})
 case('uninitialized-bool',[main([('load',0),('not',),('return',)],['Bool'])],False,True)
 case('branch-only',[main([('bool',0),('jump-false-pop',3),('bool',1),('store',0),('load',0),('return',)],['Bool'])],False,True)
 case('loop-zero',[main([('bool',0),('jump-false-pop',4),('bool',1),('store',0),('jump',-4),('load',0),('return',)],['Bool'])],False,True)
 case('both-arms',[main([('bool',0),('jump-false-pop',4),('bool',1),('store',0),('jump',3),('bool',0),('store',0),('load',0),('return',)],['Bool'])],True,True)
 case('dominating-store',[main([('bool',1),('store',0),('load',0),('return',)],['Bool'])],True,True)
 case('wrong-main-arity',[main([('load',0),('return',)],['Bool'],['Bool'])],False,True)
 case('target-outside',[main([('jump',99),('bool',1),('return',)])],False,False)
 case('join-type',[main([('bool',0),('jump-false-pop',3),('bool',1),('jump',2),('int',1),('return',)])],False,False)
 case('wrong-call',[fn('id',[('load',0),('return',)],['Bool'],['Bool']),main([('int',1),('call',0),('return',)])],False,False)
 case('unknown-dead',[main([('jump',2),('unknown',),('bool',1),('return',)])],False,True)
 if version!='89-control':
  case('invalid-bytes',[main([('bytes',0,[256]),('byte-len',),('return',)],ret='Int')],False,False)
 return cases
def run():
 root=P(sys.argv[1]).resolve(); bin=P(sys.argv[2]).resolve(); out=P(sys.argv[3]).resolve()
 assert sha(bin.read_bytes())==PIN
 m=manifest(root)
 if len(sys.argv)>4 and sys.argv[4]=='--manifest': print(js(m).decode(),end='');return
 out.mkdir(exist_ok=False)
 results={}
 for v in VERSIONS:
  src=root/('singularity-lab'+v); work=out/v;work.mkdir()
  for f in FILES:(work/f).write_bytes((src/f).read_bytes())
  (work/'export.xsh').write_text(EXPORT);(work/'verify.xsh').write_text(VERIFY)
  cases=fixtures(src,v); allm=mutations(v)
  write(work/'cases.json',[{'id':r['id'],'source':r['source']} for r in cases])
  write(work/'mutants.json',[{'id':r['id'],'program':r['program']} for r in allm])
  env={**os.environ,'XSH_MODULE_PATH':str(work),'XSH_PREPARED_CACHE':'off'}
  def invoke(script,input):
   cp=subprocess.run(['nice','-n','10',str(bin),script,'--',input],cwd=work,env=env,capture_output=True,timeout=90)
   (work/(script+'.stdout')).write_bytes(cp.stdout);(work/(script+'.stderr')).write_bytes(cp.stderr)
   assert cp.returncode==0 and not cp.stderr,(v,script,cp.returncode,cp.stderr)
   return {r['id']:r for r in map(json.loads,cp.stdout.splitlines())}
  if v=='89-control':
   previous=P(sys.argv[4]).resolve()/v
   for script,expected in [('export.xsh','dfe2521383f64e57f6a1119a75e6db26b30501a711b5482b36c10bd510991398'),('verify.xsh','2115e244d80c122ade3d0044ba96f87886c4a273c4dc145d303febe489d871d5')]:
    assert (previous/script).read_bytes()==(work/script).read_bytes()
    data=(previous/(script+'.stdout')).read_bytes()
    assert sha(data)==expected and not (previous/(script+'.stderr')).read_bytes()
    (work/(script+'.stdout')).write_bytes(data);(work/(script+'.stderr')).write_bytes(b'')
   for f in ['cases.json','mutants.json']+FILES:assert (previous/f).read_bytes()==(work/f).read_bytes()
   actual={r['id']:r for r in map(json.loads,(work/'export.xsh.stdout').read_bytes().splitlines())}
   negative={r['id']:r for r in map(json.loads,(work/'verify.xsh.stdout').read_bytes().splitlines())}
  else:
   actual=invoke('export.xsh','cases.json'); negative=invoke('verify.xsh','mutants.json')
  assert set(actual)=={r['id'] for r in cases} and set(negative)=={r['id'] for r in allm}
  rows=[]
  for r in cases:
   a=actual[r['id']];p=a['program']; want={'success':True,'runtime':True,'budget':True,'static-refuse':False,'scope-refuse':False}[r['kind']]
   assert p['admitted']==want and a['verified']==want,(v,r['id'],r['kind'],p['reason'])
   if not want: assert not p['functions'] and p['reason']
   rows.append({'id':r['id'],'kind':r['kind'],'ir_sha256':sha(js(p)),'program':p,'actual_verify':a['verified'],'audit':verify(p,v) if want else None})
  controls=[]
  for r in allm:
   a=verify(r['program'],v); current=negative[r['id']]['verified']
   controls.append({**r,'audit':a,'actual_verify':current})
   assert a['accepted']==r['want'] and current==r['current_expected'],(v,r['id'],a,current)
  results[v]={'cases':rows,'mutations':controls,'compiler_sources':m[v]['sources'],'raw_export_sha256':sha((work/'export.xsh.stdout').read_bytes()),'raw_verify_sha256':sha((work/'verify.xsh.stdout').read_bytes())}
 write(out/'result.json',results)
 print({v:{'admitted':sum(r['program']['admitted'] for r in z['cases']),'certified':sum(bool(r['audit'] and r['audit']['accepted']) for r in z['cases']),'held':[(r['id'],r['audit']['reason']) for r in z['cases'] if r['audit'] and not r['audit']['accepted']], 'mutations':len(z['mutations'])} for v,z in results.items()})
if __name__=='__main__':run()
