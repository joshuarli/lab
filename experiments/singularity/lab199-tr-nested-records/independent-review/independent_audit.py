"""Independent typed/init worklist for actual ordinary stage1 Programs; no execution."""
import collections,json,re,hashlib
from collections import deque,Counter
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
LEAF={'Int','Bool','Bytes','List[Int]','Str'}
RESERVED={'Int','Bool','Bytes','List','Str','Error','Result','OptionalInt','ParsedInt','Ok','Err'}
class Reject(Exception): pass
def require(ok,msg):
 if not ok: raise Reject(msg)
def integer(x): return type(x) is int and -(2**63)<=x<2**63
BASE={'int','bool','load','store','+','/','<','not','jump','jump-false-pop','return'}
SCALAR=BASE|{'and-skip','or-skip','neg','==','!=','-','*','%','<=','>','>=','call'}
BYTE={'bytes','byte-len','byte-at','fallback-skip'}
COLL={'list-build','list-len','list-index','list-index-end','list-set','list-concat','wide-record','field-value','field-overflow','range-step'}
BRANCH={'jump','jump-false-pop','and-skip','or-skip','fallback-skip'}
def type_name(s):return isinstance(s,str) and re.fullmatch(r'[A-Z][A-Za-z0-9_]*',s) is not None
def field_name(s):return isinstance(s,str) and re.fullmatch(r'[a-z_][A-Za-z0-9_]*',s) is not None
def validate_schemas(rows):
 require(isinstance(rows,list) and len(rows)<=16,'schema count')
 seen={};enums=set()
 def fields(vals,enum=False,record=False):
  require(isinstance(vals,list) and len(vals)<=16,'field count')
  names=[]
  for i,f in enumerate(vals):
   require(set(f)=={'name','kind'} and field_name(f['name']) and (f['kind'] in LEAF or record and f['kind'] in seen and seen[f['kind']]['kind']=='record') and f['name'] not in names,'canonical finite leaf field')
   require(not enum or f['name']==f'_{i}','canonical enum positional name')
   names.append(f['name'])
 for row in rows:
  require(set(row)=={'name','kind','fields','variants'},'schema row shape')
  name=row['name'];k=row['kind']
  require(type_name(name) and name not in RESERVED and name not in seen and k in ('record','enum','error'),'canonical schema identity')
  if k=='record':
   require(bool(row['fields']) and not row['variants'],'record shape')
   fields(row['fields'],record=True)
   def layout(t):
    depths=[1];total=0
    for f in t['fields']:
     total+=1
     if f['kind'] not in LEAF:
      depth,rows=layout(seen[f['kind']]);depths.append(depth+1);total+=rows
    return max(depths),total
   depth,size=layout(row)
   require(depth<=4 and size<=256,'ordered record DAG finite shape')
  else:
   require(not row['fields'] and isinstance(row['variants'],list) and 0<len(row['variants'])<=32,'variant shape')
   local=set()
   for v in row['variants']:
    require(set(v)=={'name','fields'} and type_name(v['name']) and v['name'] not in local,'variant local identity')
    if k=='enum':
     require(v['name'] not in enums|{'Ok','Err'},'enum namespace collision');enums.add(v['name'])
    local.add(v['name']);fields(v['fields'],k=='enum')
  seen[name]=row
 return seen
def result_kind(v,e):return 'Result['+v+('' if e=='Error' else ','+e)+']'
def parts(kind):
 if not isinstance(kind,str) or not kind.startswith('Result[') or not kind.endswith(']'):return None
 a=kind[7:-1].split(',')
 if len(a) not in (1,2) or not a[0]:return None
 v,e=a[0],a[1] if len(a)==2 else 'Error'
 return (v,e) if result_kind(v,e)==kind else None
def compatible_error(actual,wanted,schema):
 return (actual==wanted and (actual=='Error' or actual in schema and schema[actual]['kind']=='error')) or (wanted=='Error' and actual in schema and schema[actual]['kind']=='error')
def validate_observer(obs,ret,schema):
 require(isinstance(obs,str),'observer encoding')
 def json_compatible(t,checked=False):
  return t in ({'Int','Bool','List[Int]','Str'} if checked else {'Int','Bool','List[Int]'}) or t in schema and schema[t]['kind']=='record' and all(x['kind'] in LEAF-{'Bytes'} for x in schema[t]['fields'])
 def message(v):return any(x['name']=='message' and x['kind']=='Str' for x in v['fields'])
 rp=parts(ret)
 if rp is None:
  require(obs=='' and json_compatible(ret),'non-Result entry observer closure');return
 value,error=rp
 require(json_compatible(value,True),'Result observer success domain')
 require(error=='Error' or error in schema and schema[error]['kind']=='error','Result observer error domain')
 for name,r in schema.items():
  if r['kind']=='error' and (error=='Error' or error==name):
   require(all(message(v) for v in r['variants']),'Result observer missing error message')
 split=obs.split('.')
 require(len(split)==2 and split[0] in schema and schema[split[0]]['kind']=='error','observer family')
 variants=[v for v in schema[split[0]]['variants'] if v['name']==split[1]]
 require(len(variants)==1 and message(variants[0]),'observer variant/message')
 # An intentional different-family test is legal and can yield nominal:false.
def verify(p):
 cert=[]
 try:
  require(p['admitted'] is True and p['reason']=='','not admitted')
  fs=p['functions']; require(0<len(fs)<=16,'function count')
  require(set(p)=={'admitted','reason','functions','schemas','observer'},'program shape')
  allschemas=p['schemas']; schema=validate_schemas(allschemas)
  kinds=LEAF | {'OptionalInt','ParsedInt','List[Int]?'} | set(schema)
  errors={'Error'}|{name for name,r in schema.items() if r['kind']=='error'}
  values=LEAF|{name for name,r in schema.items() if r['kind'] in ('record','enum')}
  kinds|={result_kind(val,err) for val in values for err in errors}
  ops=SCALAR|BYTE|(COLL-{'wide-record','field-value','field-overflow'})|{'text','record-build','record-field','nested-record-build','nested-record-field','variant-build','result-ok','result-err','result-is-ok','result-is-err','result-try','optional-list-none','optional-list-some','str-byte-len','str-concat','str-slice','str-slice-rest','str-parse-int','regex-match'}
  require(fs[-1]['name']=='main' and fs[-1]['params']==[],'main entry ABI')
  validate_observer(p['observer'],fs[-1]['return_type'],schema)
  require(len({f['name'] for f in fs})==len(fs),'duplicate functions')
  for fi,f in enumerate(fs):
   n=len(f['code']); kindsf=f['slot_types']; args=f['params']; ret=f['return_type']
   require(n>0 and integer(f['slots']) and f['slots']==len(kindsf),'slot count')
   require(kindsf[:len(args)]==args and len(args)<=len(kindsf),'parameter prefix')
   require(all(t in kinds for t in kindsf) and set(args)<=kinds-{'OptionalInt','ParsedInt'} and ret in kinds-{'OptionalInt','ParsedInt'},'declared type/ABI')
   for pc,r in enumerate(f['code']):
    op=r['op']; arg=r['arg']; payload=r.get('data',[])
    require(set(r)=={'op','arg','data','kind'},'instruction shape')
    require(op in ops,f'unsupported opcode: {op} at {fi}:{pc}')
    require(integer(arg) and isinstance(payload,list) and isinstance(r['kind'],str),'instruction encoding')
    if op in BRANCH: require(0<=pc+arg<n,f'branch target {fi}:{pc}')
    if op in {'load','store'}: require(0<=arg<len(kindsf),f'slot index {fi}:{pc}')
    if op=='call': require(0<=arg<fi,f'call target {fi}:{pc}')
    if op=='bool': require(arg in (0,1),'bool encoding')
    if op in {'bytes','text','regex-match'}:
     require(len(payload)<=1024 and all(integer(v) and 0<=v<=255 for v in payload),'byte payload')
     if op in {'text','regex-match'}:
      try: text=bytes(payload).decode('utf-8',errors='strict')
      except UnicodeDecodeError: raise Reject('invalid text UTF-8')
      if op=='regex-match':
       # Independent syntax check for selected simple patterns only. This is
       # not an assertion that Python and XSH regex dialects are identical.
       try: re.compile(text)
       except re.error: raise Reject('regex syntax outside independent witness scope')
    elif op in {'record-build','record-field','nested-record-build','nested-record-field','variant-build'}:
     require(0<=arg<len(allschemas),'schema owner index')
     owner=allschemas[arg]
     if op in {'record-build','nested-record-build'}:
      require(owner['kind']=='record','record owner kind')
      require((op=='nested-record-build')==any(x['kind'] not in LEAF for x in owner['fields']),'physical build domain')
      require(all(integer(i) for i in payload) and sorted(payload)==list(range(len(owner['fields']))),'record field permutation')
     elif op in {'record-field','nested-record-field'}:
      require(owner['kind']=='record' and len(payload)==1 and integer(payload[0]) and 0<=payload[0]<len(owner['fields']),'record projection index')
      require((op=='nested-record-field')==any(x['kind'] not in LEAF for x in owner['fields']),'physical projection domain')
     else:
      require(owner['kind'] in ('enum','error') and len(payload)==1 and integer(payload[0]) and 0<=payload[0]<len(owner['variants']),'variant owner/index')
    else: require(payload==[],'unexpected payload')
    if op=='list-build': require(0<=arg<=1024,'list operand count')
    if op not in BRANCH|{'load','store','call','int','bool','list-build','record-build','record-field','nested-record-build','nested-record-field','variant-build'}:require(arg==0,'unused argument')
    if op in {'result-ok','result-err'}:require(r['kind'] in kinds and parts(r['kind']) is not None,'canonical Result kind')
    else:require(r['kind']=='','unused kind')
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
     require(len(s)>=2 and s[-2]==s[-1] and s[-1] in kinds-{'ParsedInt'},f'comparison {fi}:{pc}')
     out=s[:-2]+('Bool',)
    elif op=='neg': out=unary('Int','Int')
    elif op=='not': out=unary('Bool','Bool')
    elif op=='text': out=s+('Str',)
    elif op=='str-byte-len': out=unary('Str','Int')
    elif op=='str-concat': out=binary('Str','Str','Str')
    elif op=='str-slice': out=pop('Str','Int','Int')+('Str',)
    elif op=='str-slice-rest': out=binary('Str','Int','Str')
    elif op=='str-parse-int': out=unary('Str','ParsedInt')
    elif op=='regex-match': out=unary('Str','Bool')
    elif op=='optional-list-none': out=s+('List[Int]?',)
    elif op=='optional-list-some': out=unary('List[Int]','List[Int]?')
    elif op in {'record-build','nested-record-build'}:
     owner=allschemas[arg];out=pop(*(owner['fields'][i]['kind'] for i in f['code'][pc]['data']))+(owner['name'],)
    elif op in {'record-field','nested-record-field'}:
     owner=allschemas[arg];out=unary(owner['name'],owner['fields'][f['code'][pc]['data'][0]]['kind'])
    elif op=='variant-build':
     owner=allschemas[arg];variant=owner['variants'][f['code'][pc]['data'][0]]
     out=pop(*(x['kind'] for x in variant['fields']))+(owner['name'],)
    elif op in {'result-ok','result-err'}:
     rk=f['code'][pc]['kind'];ok,err=parts(rk)
     if op=='result-ok':out=unary(ok,rk)
     else:
      require(bool(s) and compatible_error(s[-1],err,schema),f'Err nominal operand {fi}:{pc}')
      out=s[:-1]+(rk,)
    elif op in {'result-is-ok','result-is-err','result-try'}:
     require(bool(s) and parts(s[-1]) is not None and s[-1] in kinds,f'Result operand {fi}:{pc}')
     ok,err=parts(s[-1])
     if op=='result-try':
      target=parts(ret)
      require(target is not None and compatible_error(err,target[1],schema),f'checked terminal ABI {fi}:{pc}')
      out=s[:-1]+(ok,)
      checked[pc]={'return':ret,'operand':s[-1],'source_error':err,'target_error':target[1],'result_operand':len(s)-1,'discarded_prefix':list(s[:-1])}
     else:out=s[:-1]+('Bool',)
    elif op=='bytes': out=s+('Bytes',)
    elif op=='byte-len': out=unary('Bytes','Int')
    elif op=='byte-at': out=binary('Bytes','Int','OptionalInt')
    elif op=='list-build': out=pop(*(['Int']*arg))+('List[Int]',)
    elif op=='list-len': out=unary('List[Int]','Int')
    elif op in {'list-index','list-index-end'}: out=binary('List[Int]','Int','Int')
    elif op=='list-set': out=pop('List[Int]','Int','Int')+('List[Int]',)
    elif op=='list-concat': out=binary('List[Int]','List[Int]','List[Int]')
    elif op=='call': out=pop(*fs[arg]['params'])+(fs[arg]['return_type'],)
    elif op=='return':
     require(s==(ret,),f'return signature {fi}:{pc}');saw=True;edges[pc]=[];continue
    elif op=='jump': out=s
    elif op in {'and-skip','or-skip','jump-false-pop'}: out=pop('Bool')
    elif op=='fallback-skip':
     require(bool(s) and s[-1] in {'OptionalInt','ParsedInt','List[Int]?'},f'fallback operand {fi}:{pc}')
     out=s[:-1]
    else: raise Reject('unhandled opcode '+op)
    if op=='jump': succ=[(pc+arg,out)]
    elif op=='jump-false-pop': succ=[(pc+arg,out),(pc+1,out)]
    elif op in {'and-skip','or-skip'}: succ=[(pc+arg,s),(pc+1,out)]
    elif op=='fallback-skip': succ=[(pc+arg,out+(('List[Int]' if s[-1]=='List[Int]?' else 'Int'),)),(pc+1,out)]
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
    require(f['code'][pc]['op']=='result-try' and states[pc][0][-1:]==(terminal['operand'],) and ret==terminal['return'] and compatible_error(terminal['source_error'],terminal['target_error'],schema) and terminal['discarded_prefix']==list(states[pc][0][:-1]),'checked terminal contract')
   cert.append({'name':f['name'],'states':[{'stack':list(states[i][0]),'init':sorted(states[i][1])} for i in range(n)],'edges':sum(map(len,edges.values())),
    'checked_exits':checked, 'backedges':sum(dst<=pc for pc,es in edges.items() for dst,_,_ in es),
    'base_only':all(r['op'] in BASE for r in f['code']) and set(kindsf+[ret])<={'Int','Bool'},
    'ops':dict(Counter(r['op'] for r in f['code']))})
  return {'accepted':True,'functions':cert}
 except Reject as e: return {'accepted':False,'reason':str(e),'functions':cert}
