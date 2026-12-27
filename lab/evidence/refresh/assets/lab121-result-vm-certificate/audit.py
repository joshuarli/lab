import base64, copy, gzip, hashlib, json, os, pathlib, subprocess, sys
from collections import deque, Counter
from dataclasses import dataclass
P=pathlib.Path
PIN='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
FILES=['pipeline.xsh','lexer.xsh','numeric.xsh','parser.xsh','control_parser.xsh','function_parser.xsh']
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
  if version in ('103-collections','114-result','118-result'): kinds|={'List[Int]','WideSum'};returns|={'List[Int]','WideSum'};ops|=COLL
  if version in ('114-result','118-result'):
   kinds|={'Result[Int]','TarError.Invalid'};returns|={'Result[Int]'};ops|={'tar-invalid','result-ok','result-err','result-is-ok','result-is-err','result-try'}
  require(fs[-1]['name']=='main' and fs[-1]['params']==[],'main entry ABI')
  require(len({f['name'] for f in fs})==len(fs),'duplicate functions')
  for fi,f in enumerate(fs):
   n=len(f['code']); kindsf=f['slot_types']; args=f['params']; ret=f['return_type']
   require(n>0 and integer(f['slots']) and f['slots']==len(kindsf),'slot count')
   require(kindsf[:len(args)]==args and len(args)<=len(kindsf),'parameter prefix')
   require(all(t in kinds for t in kindsf) and set(args)<=kinds-{'OptionalInt','TarError.Invalid'} and ret in returns,'declared type')
   for pc,r in enumerate(f['code']):
    op=r['op']; arg=r['arg']; payload=r.get('data',[])
    require(set(r)==({'op','arg'} if version=='89-control' else {'op','arg','data'}),'instruction shape')
    require(op in ops,f'unsupported opcode: {op} at {fi}:{pc}')
    require(integer(arg) and isinstance(payload,list),'instruction encoding')
    if op in BRANCH: require(0<=pc+arg<n,f'branch target {fi}:{pc}')
    if op in {'load','store'}: require(0<=arg<len(kindsf),f'slot index {fi}:{pc}')
    if op=='call': require(0<=arg<fi,f'call target {fi}:{pc}')
    if op=='bool': require(arg in (0,1),'bool encoding')
    if op in {'bytes','tar-invalid'}:
     require(len(payload)<=1024 and all(integer(v) and 0<=v<=255 for v in payload),'byte payload')
     if op=='tar-invalid':
      try: bytes(payload).decode('utf-8',errors='strict')
      except UnicodeDecodeError: raise Reject('TarError literal invalid UTF-8')
    else: require(payload==[],'unexpected payload')
    if op=='list-build': require(0<=arg<=1024,'list operand count')
    if op not in BRANCH|{'load','store','call','int','bool','list-build'}: require(arg==0,'unused argument')
   # Worklist greatest conservative init at first incoming edge, shrinking at joins.
   states={0:((),frozenset(range(len(args))))}; q=deque([0]); edges={}; saw=False; checked={}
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
    elif op=='tar-invalid': out=s+('TarError.Invalid',)
    elif op=='result-ok': out=unary('Int','Result[Int]')
    elif op=='result-err': out=unary('TarError.Invalid','Result[Int]')
    elif op in {'result-is-ok','result-is-err'}: out=unary('Result[Int]','Bool')
    elif op=='result-try':
     require(ret=='Result[Int]',f'propagation return ABI {fi}:{pc}')
     out=unary('Result[Int]','Int')
     # On Err, no ordinary successor and return the same Result to caller;
     # the lower stack is discarded. Keep a separate terminal certificate.
     checked[pc]={'return':'Result[Int]','result_operand':len(s)-1,'discarded_prefix':list(s[:-1])}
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
   for pc,terminal in checked.items():
    require(f['code'][pc]['op']=='result-try' and states[pc][0][-1:] == ('Result[Int]',) and ret==terminal['return']=='Result[Int]' and terminal['discarded_prefix']==list(states[pc][0][:-1]), 'checked terminal contract')
   cert.append({'name':f['name'],'states':[{'stack':list(states[i][0]),'init':sorted(states[i][1])} for i in range(n)],'edges':sum(map(len,edges.values())),
    'checked_exits':checked, 'backedges':sum(dst<=pc for pc,es in edges.items() for dst,_,_ in es),
    'base_only':all(r['op'] in BASE for r in f['code']) and set(kindsf+[ret])<={'Int','Bool'},
    'ops':dict(Counter(r['op'] for r in f['code']))})
  return {'accepted':True,'functions':cert}
 except Reject as e: return {'accepted':False,'reason':str(e),'functions':cert}
IDS=['octal-0-0','octal-20-0','start-upper-overflow','tandem-valid','tandem-first-invalid','tandem-second-invalid','tandem-real-overflow-first','first-0-1','first-1-0','first-2-1','first-3-2','alias-err','alias-ok','inspect-err','inspect-ok','dead-checked-failure','guarded-nested-break','unicode-message','empty-message','wrong-ok-payload','wrong-error-payload','wrong-inspection-type','propagation-nonresult','unsupported-bare-break','unsupported-pattern']
def fixture_rows(src):
 a=json.loads(gzip.decompress(base64.b64decode((src/'fixtures.json.gz.b64').read_bytes())))
 b=json.loads(gzip.decompress(base64.b64decode((src/'runner-cases.json.gz.b64').read_bytes())))
 a={x['id']:x for x in a};b={x['id']:x for x in b}
 result=[]
 for id in IDS:
  x=a[id];y=b[id]
  assert x['source']==y['source']
  assert {'success':'success','runtime':'runtime','static-refuse':'refuse','scope-refuse':'refuse'}[x['kind']]==y['oracle']
  result.append({**y,'kind':x['kind'],'sha256':sha(x['source'].encode())})
 return result
def mutations():
 def ins(op,arg=0,data=[]): return {'op':op,'arg':arg,'data':data}
 def fn(name,code,slots=[],params=[],ret='Result[Int]'):
  return {'name':name,'params':params,'return_type':ret,'slots':len(slots),'slot_types':slots,'code':[ins(*r) for r in code]}
 def main(code,slots=[],params=[],ret='Result[Int]'):return fn('main',code,slots,params,ret)
 cases=[]
 def case(id,fs,want,current):cases.append({'id':id,'program':{'admitted':True,'reason':'','functions':fs},'want':want,'current_expected':current})
 # Constructors, status/propagation tags, nonempty lower stack terminated by Err.
 case('valid-ok',[main([('int',7),('result-ok',),('return',)])],True,True)
 case('valid-unicode-err',[main([('tar-invalid',0,[195,169]),('result-err',),('return',)])],True,True)
 case('valid-propagation-prefix',[main([('int',4),('tar-invalid',0,[120]),('result-err',),('result-try',),('+',),('result-ok',),('return',)])],True,True)
 case('wrong-ok-tag',[main([('bool',1),('result-ok',),('return',)])],False,False)
 case('wrong-err-tag',[main([('int',1),('result-err',),('return',)])],False,False)
 case('invalid-utf8',[main([('tar-invalid',0,[195]),('result-err',),('return',)])],False,False)
 case('invalid-byte',[main([('tar-invalid',0,[256]),('result-err',),('return',)])],False,False)
 case('wrong-inspection',[main([('int',1),('result-is-ok',),('return',)],ret='Bool')],False,False)
 case('wrong-try-tag',[main([('int',1),('result-try',),('result-ok',),('return',)])],False,False)
 case('wrong-try-return',[main([('int',1),('result-ok',),('result-try',),('return',)],ret='Int')],False,False)
 case('uninitialized-result',[main([('load',0),('result-try',),('result-ok',),('return',)],['Result[Int]'])],False,True)
 case('branch-only-result',[main([('bool',0),('jump-false-pop',4),('int',1),('result-ok',),('store',0),('load',0),('return',)],['Result[Int]'])],False,True)
 case('loop-zero-result',[main([('bool',0),('jump-false-pop',5),('int',1),('result-ok',),('store',0),('jump',-5),('load',0),('return',)],['Result[Int]'])],False,True)
 case('valid-both-arms-result',[main([('bool',0),('jump-false-pop',5),('int',1),('result-ok',),('store',0),('jump',4),('tar-invalid',0,[120]),('result-err',),('store',0),('load',0),('return',)],['Result[Int]'])],True,True)
 case('wrong-main-result-arg',[main([('load',0),('return',)],['Result[Int]'],['Result[Int]'])],False,True)
 case('wrong-entry-error-tag',[main([('tar-invalid',0,[120]),('return',)],ret='TarError.Invalid')],False,True)
 case('wrong-error-parameter-abi',[fn('id',[('load',0),('result-err',),('return',)],['TarError.Invalid'],['TarError.Invalid']),main([('tar-invalid',0,[120]),('call',0),('return',)])],False,True)
 case('wrong-result-call',[fn('id',[('load',0),('return',)],['Result[Int]'],['Result[Int]']),main([('int',1),('call',0),('return',)])],False,False)
 case('unresolved-break-marker',[main([('break-placeholder',),('int',1),('result-ok',),('return',)])],False,False)
 case('bad-break-target',[main([('bool',1),('jump-false-pop',2),('jump',99),('int',1),('result-ok',),('return',)])],False,False)
 case('unsupported-handler',[main([('handler',),('int',1),('result-ok',),('return',)])],False,False)
 case('hidden-handler',[main([('jump',2),('handler',),('int',1),('result-ok',),('return',)])],False,True)
 case('noncanonical-result-arg',[main([('int',1),('result-ok',9),('return',)])],False,True)
 case('noncanonical-result-payload',[main([('int',1),('result-ok',0,[120]),('return',)])],False,True)
 return cases
RUN='''use pipeline
type Case = {id: Str, source: Str, program: pipeline.Program}
type Receipt = {id: Str, matched: Bool, result: pipeline.Execution, stdout: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let fresh = pipeline.compile(case.source)
  assert fresh.admitted and pipeline.verify_program(fresh) and fresh == case.program
  let result = pipeline.execute(fresh)
  let stdout = if result.ok { pipeline.render(result.value)? + "\\n" } else { "" }
  print ${json.encode(Receipt(id: case.id, matched: true, result: result, stdout: stdout))?}
}
'''
def manifest(src):
 return {'files':{f:sha((src/f).read_bytes()) for f in FILES+['fixtures.json.gz.b64','runner-cases.json.gz.b64']},'cases':[{k:r[k] for k in ('id','kind','sha256','oracle','reference_status','reference_stdout','reference_error')} for r in fixture_rows(src)],'mutations':mutations()}
def run():
 src=P(sys.argv[1]).resolve();bin=P(sys.argv[2]).resolve();out=P(sys.argv[3]).resolve()
 assert sha(bin.read_bytes())==PIN
 m=manifest(src)
 if len(sys.argv)>4 and sys.argv[4]=='--manifest': print(js(m).decode(),end='');return
 out.mkdir(exist_ok=False)
 for f in FILES:(out/f).write_bytes((src/f).read_bytes())
 for n,s in [('export.xsh',EXPORT),('verify.xsh',VERIFY),('run.xsh',RUN)]:(out/n).write_text(s)
 cases=fixture_rows(src);bad=mutations()
 write(out/'cases.json',[{'id':r['id'],'source':r['source']} for r in cases])
 write(out/'mutants.json',[{'id':r['id'],'program':r['program']} for r in bad])
 env={**os.environ,'XSH_MODULE_PATH':str(out),'XSH_PREPARED_CACHE':'off'}
 def invoke(script,input,force=False):
  e=dict(env)
  if force:e['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
  else:e.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
  cp=subprocess.run(['nice','-n','10',str(bin),script,'--',input],cwd=out,env=e,capture_output=True,timeout=90)
  tag=script+('-forced' if force else '')
  (out/(tag+'.stdout')).write_bytes(cp.stdout);(out/(tag+'.stderr')).write_bytes(cp.stderr)
  assert cp.returncode==0 and not cp.stderr,(script,cp.returncode,cp.stderr)
  rows=list(map(json.loads,cp.stdout.splitlines()));assert len(rows)==len({r['id'] for r in rows})
  return {r['id']:r for r in rows}
 actual=invoke('export.xsh','cases.json'); negative=invoke('verify.xsh','mutants.json')
 assert set(actual)=={r['id'] for r in cases} and set(negative)=={r['id'] for r in bad}
 rows=[];stable=[]
 for r in cases:
  a=actual[r['id']];p=a['program']; want=r['oracle']!='refuse'
  assert p['admitted']==want and a['verified']==want,(r['id'],p['reason'])
  if not want: assert not p['functions'] and p['reason']
  cert=verify(p,'114-result') if want else None
  rows.append({'id':r['id'],'program':p,'ir_sha256':sha(js(p)),'actual_verify':a['verified'],'certificate':cert})
  if cert and cert['accepted']:stable.append({'id':r['id'],'source':r['source'],'program':p})
 controls=[]
 for r in bad:
  a=verify(r['program'],'114-result'); current=negative[r['id']]['verified']
  controls.append({**r,'audit':a,'actual_verify':current})
  assert a['accepted']==r['want'] and current==r['current_expected'],(r['id'],a,current)
 # Execute only freshly compiled exact genuine source with independently certified bytecode.
 # Mutant data is never read by this adapter. Do not execute held genuine outputs.
 write(out/'certified-cases.json',stable)
 ordinary=invoke('run.xsh','certified-cases.json');forced=invoke('run.xsh','certified-cases.json',True)
 assert ordinary==forced and set(ordinary)=={r['id'] for r in stable}
 for r in cases:
  if r['id'] not in ordinary:continue
  d=ordinary[r['id']];v=d['result']['value']
  assert d['matched']
  if r['oracle']=='runtime':
   assert not d['result']['ok'] and d['result']['error']==r['reference_error'] and d['stdout']==''
  else:
   assert d['result']['ok'] and d['result']['error']=='' and d['stdout']==r['reference_stdout'],(r['id'],d,r['reference_stdout'])
   assert v['kind']=='Result[Int]'
   real=json.loads(r['reference_stdout'])
   assert v['present']==real['ok']
   if v['present']:assert v['integer']==real['value'] and v['data']==[] and not v['boolean']
   else:assert v['integer']==0 and bytes(v['data']).decode('utf-8')==real['message'] and real['nominal'] and not v['boolean']
 result={'manifest_sha256':sha(js(m)),'cases':rows,'controls':controls,'runs':ordinary}
 write(out/'result.json',result)
 print({'cases':len(rows),'certified':len(stable),'held':[(r['id'],r['certificate']['reason']) for r in rows if r['certificate'] and not r['certificate']['accepted']],'controls':len(controls),'runtime_replays':2*len(stable)})
if __name__=='__main__':run()
