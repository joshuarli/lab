import hashlib,json,collections,struct,sys
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
lab48=Path(sys.argv[1]).read_text()
assert sha(lab48.encode())=='a501098940a93c4fb1362602839dda84b36bcaedf5001c00c1c51d6541a6abf9'
lab57=Path(sys.argv[2]).read_text()
assert sha(lab57.encode())=='06436975e4ea23427a50704c42c015b77cbc48cea3e8d970da6be3214a51655d'
# Load the frozen LAB57 definitions only, giving its expected LAB48 argv.
exec(lab57[lab57.index('def sha('):lab57.index('# Independent synthetic typed controls; raw integer same word must not count.')].replace('Path(sys.argv[1]).read_text()','lab48'))
assert FIRST==2099
exec(lab48[lab48.index('def word('):lab48.index('def offsets(')])
TYPE_TAGS='Any Null Bool Int Float Duration Str Bytes Digest FsTree Regex Path List Map Stream Record Module Result Status EnvPathList Error ErrorFamily ErrorVariant ErrorFacet ProcessError Function Command ProcessHandle NetJob FsRoot FsFile SharedMap Unit Tag Optional UInt ErasedRecord DynamicModule ExactModule Union Callable Validated Nominal Set Bounded FsLock SchemeCallable SshSession SqliteDb TcpListener TcpConnection UdpSocket HttpStream Http2Connection'.split()
def sem(r,emit,a):
    def anchored(name,fmt):
        at=r.i;rows=r.vec(fmt);a[name]=[at,len(rows),r.i];return rows
    start=r.i;owner=r.u(8);count=r.u()
    if not owner:raise ValueError('semantic owner identity')
    tags=anchored('type_tags','B');data=anchored('type_data','II');extra=anchored('type_extra','I')
    if len(tags)!=len(data):raise ValueError('type/data mismatch')
    for j,((t,),(lhs,rhs)) in enumerate(zip(tags,data)):
        if t>=len(TYPE_TAGS):raise ValueError('type tag')
        tag=TYPE_TAGS[t];at=a['type_data'][0]+4+j*8
        if tag in ('ErrorFamily','ErrorFacet','Tag','ErrorVariant'):
            emit(lhs,at,'Semantic.TypeLhs.'+tag,['semantic.type_data',j,tag])
        if tag in ('ErrorVariant','Nominal'):
            emit(rhs,at+4,'Semantic.TypeRhs.'+tag,['semantic.type_data',j,tag])
    indices=anchored('signature_data','II');words=[w[0] for w in anchored('signature_extra','I')]
    budget=len(words)
    for j,(at,n) in enumerate(indices):
        if at>len(words) or n>len(words)-at or n<3 or n>budget:raise ValueError('signature range or budget')
        budget-=n;ret,effects,params=words[at:at+3];e=0 if effects==NONE else effects
        if not 1<=ret<=len(tags) or 3+e+3*params!=n:raise ValueError('signature shape')
        if any(x>6 for x in words[at+3:at+3+e]):raise ValueError('signature effect')
        for k in range(params):
            pos=at+3+e+3*k;name,ty,flags=words[pos:pos+3]
            if not 1<=ty<=len(tags) or flags&~3:raise ValueError('signature parameter type/flags')
            emit(name,a['signature_extra'][0]+4+4*pos,'Semantic.SignatureWord.parameter',['semantic.signature_data',j,k])
    shapes=anchored('shapes','II');fields=anchored('shape_fields','I')
    for at,n in shapes:
        if at>len(fields) or n>len(fields)-at:raise ValueError('shape field range')
    for j,(w,) in enumerate(fields):emit(w,a['shape_fields'][0]+4+j*4,'Semantic.shape_fields.Name',['semantic.shape_fields',j])
    a['semantic']=[start,len(tags),r.i]
    return {'owner':owner,'scheme_callable_count':count,'type_rows':len(tags),'signature_rows':len(indices),'signature_word_count':len(words),'shape_rows':len(shapes),'shape_field_count':len(fields),'signature_unused_words':budget}
class Suffix:
    def __init__(self,b,start,source_count,emit):
        self.r=Reader(b);self.r.i=start;self.source_count=source_count;self.emit=emit;self.a={};self.ctx=[]
    def name(self,role):
        at=self.r.i;w=self.r.u();self.emit(w,at,role,list(self.ctx));return w
    def opt(self,f):return f() if self.r.flag() else None
    def vec(self,f,minsize=1):
        for j in range(self.r.count(minsize)):f()
    def mapping(self,key,value,minsize=1):
        seen=set()
        for j in range(self.r.count(minsize)):
            k=key()
            if k in seen:raise ValueError('duplicate map key')
            seen.add(k);value()
    def tagged(self,n):return self.r.select(n)
    def span(self):
        sid=self.r.u();lo=self.r.u(8);hi=self.r.u(8)
        if sid>=self.source_count or hi<lo or lo>NONE or hi-lo>NONE:raise ValueError('span')
    def type(self):typ(self.r,self.emit,list(self.ctx))
    def mapkey(self):
        t=self.tagged(6)
        if t in (0,3,4):
            b=self.r.raw()
            if t==0:b.decode('utf8')
            if t==4 and b'\0' in b:raise ValueError('path nul')
            return (t,b)
        if t in (1,5):return(t,self.r.take(8))
        return (t,self.r.flag())
    def wire(self):
        self.name('WireEnum.type_name');self.mapping(lambda:self.name('WireEnum.variant'),self.r.text,5)
    def value(self,depth=0):
        if depth>100:raise ValueError('value depth')
        t=self.tagged(15)
        if t==0:return
        if t==1:self.r.flag()
        elif t in (2,3,4):self.r.take(8)
        elif t in (5,8):self.r.text()
        elif t in (6,7):self.r.raw()
        elif t==9:
            seen=set()
            for _ in range(self.r.count()):
                k=self.mapkey()
                if k in seen:raise ValueError('duplicate set key')
                seen.add(k)
        elif t in (10,11):self.vec(lambda:self.value(depth+1))
        elif t==12:self.mapping(self.r.text,lambda:self.value(depth+1),5)
        elif t==13:self.mapping(self.mapkey,lambda:self.value(depth+1),2)
        elif t==14:
            self.name('LoweredTagValue.type_name');self.r.text();self.vec(lambda:self.value(depth+1));self.opt(self.wire)
    def origin(self,depth=0):
        if depth>100:raise ValueError('origin depth')
        t=self.tagged(4)
        if t==0:
            self.opt(self.r.u)
            self.mapping(lambda:self.name('PreparedConstantOrigin.Record.field'),lambda:self.origin(depth+1),5)
        elif t in (1,3):self.mapping(lambda:self.r.u(8),lambda:self.origin(depth+1),9)
        else:self.mapping(self.mapkey,lambda:self.origin(depth+1),2)
    def constant(self):
        self.value();self.opt(self.origin)
    def identity(self):
        self.opt(self.r.text);self.name('PreparedModule.SchemaIdentity.declaration');t=self.tagged(3)
        if t in (0,2):self.type()
        if t==2:self.r.text();self.r.flag()
    def component(self):
        t=self.tagged(10)
        if t in (0,7):return(t,self.name('SchemaComponent.'+('Field' if t==0 else 'CallableParameter')))
        if t==9:return(t,self.r.u())
        return(t,None)
    def instance(self):
        if self.r.u()==NONE:raise ValueError('schema definition')
        self.vec(self.type)
    def expectation(self,depth=0):
        if depth>100:raise ValueError('schema context depth')
        self.vec(self.instance,5);self.mapping(self.component,lambda:self.expectation(depth+1),2)
    def schema(self,depth=0):
        if depth>100:raise ValueError('schema depth')
        t=self.tagged(11)
        if t==0:self.tagged(3);self.schema(depth+1)
        elif t==1:self.type()
        elif t==2:self.vec(lambda:(self.name('PreparedSchema.Record.field'),self.schema(depth+1)),5)
        elif t in (3,5):self.schema(depth+1)
        elif t in (4,8):self.type();self.schema(depth+1)
        elif t==6:self.wire()
        elif t==7:self.type();self.vec(lambda:self.schema(depth+1))
        elif t==9:self.type()
        elif t==10:
            self.type();self.expectation()
            self.mapping(self.r.u,self.identity,6)
    def default(self):
        if self.tagged(2)==0:self.value()
        else:self.r.text()
    def cli_param(self):
        self.r.text();self.r.text();self.opt(self.default);self.r.flag();self.opt(self.r.text);self.opt(lambda:self.r.u(8))
    def cli(self):
        self.vec(self.cli_param,9);self.r.text();self.opt(self.r.text);self.opt(self.r.text);self.span()
    def module_plan(self):
        self.tagged(1);self.cli()
    def argcheck(self):
        if self.tagged(2)==0:self.type()
    def registered(self):
        self.opt(lambda:self.tagged(30));self.r.text();self.r.u()
        self.vec(lambda:self.r.u(8),8);self.vec(lambda:self.opt(self.argcheck))
    def cli_commands(self):
        def command():
            self.vec(self.r.text,4);self.r.text();self.cli()
        self.vec(command);self.r.text();self.span()
    def signature_cli(self):
        self.cli_commands();self.vec(lambda:self.name('ImageSignatureCli.functions'),4);self.vec(self.span,20)
        if self.tagged(2)==1:self.opt(lambda:self.r.u(8))
    def vector_section(self,n,f,minsize=1):
        start=self.r.i;count=self.r.count(minsize)
        for j in range(count):
            self.ctx=[n,j];f()
        self.a[n]=[start,count,self.r.i]
    def run(self):
        r=self.r
        for n,f,minsize in [('prepared_regexes',r.text,4),('prepared_constants',self.constant,2),('wire_enums',self.wire,8),('prepared_schemas',self.schema,1),('prepared_module_call_plans',self.module_plan,1)]:
            self.vector_section(n,f,minsize)
        start=r.i;n=r.count(5);seen=set()
        for j in range(n):
            self.ctx=['registered_calls',j];key=r.u()
            if key in seen:raise ValueError('registered call duplicate')
            seen.add(key);self.registered()
        self.a['registered_calls']=[start,n,r.i]
        self.vector_section('locations',lambda:r.take(8),8)
        self.vector_section('location_sources',lambda:r.take(4),4)
        for n,w,lim in [('runtime_ops',2,None),('assign_ops',1,6),('binary_ops',1,17),('run_kinds',1,8),('redirection_kinds',1,7)]:
            self.vector_section(n,lambda:r.u(w) if lim is None else r.select(lim),w)
        # FullLink.namespace/member are raw u32 string IDs, not Name.
        self.vector_section('links',lambda:r.take(12),12)
        self.vector_section('link_parameter_schemas',lambda:self.vec(lambda:self.opt(r.u)),4)
        self.vector_section('link_return_schemas',lambda:self.opt(r.u))
        metadata=sem(r,self.emit,self.a)
        start=r.i;self.opt(lambda:r.u(8));self.tagged(3);self.a['script_driver']=[start,1,r.i]
        start=r.i;self.ctx=['ImageRunState'];self.opt(self.signature_cli);r.flag();r.flag();r.flag();self.a['run_state']=[start,1,r.i]
        if r.i!=len(r.b):raise ValueError('final body endpoint')
        return metadata
# Delta packed roles: exact source shape of all directly identified additional
# Name-bearing payloads. Existing LAB57 known selected roles not repeated.
# LoweredCompTarget field recursion uses inline SmallVec repeat, not block list.
class DeltaPacked(Packed):
    def walk(self,spec,p,end,ctx,depth=0):
        if spec=='COMP_TARGET':
            if depth>100 or p>=end:raise ValueError('target depth/bounds')
            return super().walk(C(R,('repeat',S('CompTarget.Record.field','COMP_TARGET',R)),E),p,end,ctx,depth+1)
        if isinstance(spec,tuple) and spec[0]=='statements':
            if p>=end:raise ValueError('statement block missing')
            raw=self.extra[p]
            if not 1<=raw<=len(self.blocks):raise ValueError('statement block id')
            at,n,_,_,flags,res=self.blocks[raw-1]
            if flags&1!=1 or res!=bytes(3):raise ValueError('statement kind')
            l,h=self.region(at,n);self.exact(('repeat',R),l,h,ctx,depth+1);return p+1
        return super().walk(spec,p,end,ctx,depth)
CHECK=S(R,R,O(R))
COMP_QUAL=C(S('COMP_TARGET',R,R),S(R,R))
ASSIGN_STEP=C('AssignPath.Field',R,S(R,R),R,R)
ARG=S(C(R,R,R),R)
RUNOP=S(B(C(R,R,R)),B(S('RunEnv.name',ARG)),ARG,B(C(ARG,S(R,ARG,R))))
INS={53:S(R,B(COMP_QUAL),R),54:S(R,R,B(COMP_QUAL),R),
     67:S(R,RUNOP,BOOL,BOOL,R),68:S(B(S(R,RUNOP)),BOOL,R),69:S(RUNOP,R),
     106:('choice',{1:S(R,R,R,B(S(R,R)),B('ExprError.facet'))}),
     123:S(R,B(ASSIGN_STEP),R,R,O(CHECK),R),
     139:S(R,'COMP_TARGET',R),140:S('COMP_TARGET',R,('statements',),R)}
DR={2:S('DriverLet.target',O(R),O(CHECK),O(R),BOOL,R,R),
    3:S(R,B(S('DriverLetRecord.field',R)),'COMP_TARGET',BOOL,R),
    9:S('DriverSignalHook.signal',O(R),('statements',),B(S('DriverSignalHook.slot.name',R,R,BOOL)),R,R)}
def packed_delta(body,a,emit):
    extra=[v[0] for v in vectors(body,a,'extra','I')];blocks=vectors(body,a,'blocks','4IB3s')
    p=DeltaPacked(extra,blocks,a['extra'][0]+4,emit);counts=collections.Counter()
    tags=vectors(body,a,'tags','B');data=vectors(body,a,'data','II')
    if len(tags)!=len(data):raise ValueError('instruction count')
    for j,((tag,),row) in enumerate(zip(tags,data)):
        if tag in INS:p.row(INS[tag],*row,['tags',j,tag]);counts['tags:'+str(tag)]+=1
    # Same actual full word budget semantics as preceding source walker.
    p=DeltaPacked(extra,blocks,a['extra'][0]+4,emit)
    for j,row in enumerate(vectors(body,a,'driver_steps','11IB3s')):
        if row[11] in DR:p.row(DR[row[11]],*row[:2],['driver_steps',j,row[11]]);counts['driver_steps:'+str(row[11])]+=1
    return dict(counts)
def scan(blob,mid,roots):
    sources,syms,body=headers(blob);end,a,_=prefix(body,len(sources))
    if end!=mid['prefix_end']:raise ValueError('prefix mismatch')
    pool=mid['pool_start'];_,_,_,string_end=parse_pool(body,pool,True)
    _,_,_,byte_end=parse_pool(body,string_end,False)
    refs=[];allrefs=collections.Counter();rootids={i for i,s in enumerate(syms) if any(s.startswith(root+'/') for root in roots)}
    def emit(w,pos,role,ctx):
        i=symbol(w,len(syms));allrefs[role]+=1
        if i in rootids:
            txt=syms[i]
            for root in roots:txt=txt.replace(root,'<ROOT>')
            refs.append({'index':i,'word':w,'text':txt,'role':role,'offset':pos,'row':ctx})
    s=Suffix(body,byte_end,len(sources),emit)
    try:semantic=s.run()
    except Exception as e:raise ValueError(f'suffix at {s.r.i}; last section {next(reversed(s.a),None)}: {e}') from e
    try:delta=packed_delta(body,a,emit)
    except Exception as e:raise ValueError(f'packed delta: {e}') from e
    assert s.r.i==len(body)
    return {'image_sha':sha(blob),'byte_pool_end':byte_end,'body_end':len(body),'anchors':s.a,'semantic':semantic,'packed_delta_counts':delta,'root_symbols':len(rootids),'identified':len({h['index'] for h in refs}),'unique_positions':len({h['offset'] for h in refs}),'roles':dict(collections.Counter(h['role'] for h in refs)),'all_refs':dict(allrefs),'hits':sorted(refs,key=lambda h:(h['offset'],h['role'],h['row']))}
def refuse(f):
    try:f()
    except ValueError:return True
    raise AssertionError('unexpected success')
# exact synthetic semantic owner, 2 types (Int, Tag), 1 signature, one shape field.
def enc(fmt,*vals):return struct.pack('<'+fmt,*vals)
def v(fmt,rows):return enc('I',len(rows))+b''.join(enc(fmt,*row) for row in rows)
def sample(tag=33,words=None,shape=(0,1),sym=FIRST):
    if words is None:words=[1,0,1,sym,1,0]
    return enc('QI',1,0)+v('B',[(3,),(tag,)])+v('II',[(0,0),(sym,0)])+v('I',[(sym,)])+v('II',[(0,len(words))])+v('I',[(w,) for w in words])+v('II',[shape])+v('I',[(sym,)])
hits=[]
def ce(w,p,role,ctx):
    symbol(w,1);hits.append((w,role))
assert sem(Reader(sample()),ce,{})['type_rows']==2
assert [r for _,r in hits]==['Semantic.TypeLhs.Tag','Semantic.SignatureWord.parameter','Semantic.shape_fields.Name']
tests={'exact_roles':True,'numeric_collision_not_ref':len(hits)==3,
       'truncated':refuse(lambda:sem(Reader(sample()[:-1]),ce,{})),
       'type_tag':refuse(lambda:sem(Reader(sample(tag=255)),ce,{})),
       'shape_bounds':refuse(lambda:sem(Reader(sample(shape=(1,1))),ce,{})),
       'signature_count':refuse(lambda:sem(Reader(sample(words=[1,0,2,FIRST,1,0])),ce,{})),
       'signature_effect':refuse(lambda:sem(Reader(sample(words=[1,1,1,7,FIRST,1,0])),ce,{})),
       'signature_type':refuse(lambda:sem(Reader(sample(words=[1,0,1,FIRST,99,0])),ce,{})),
       'symbol_out_of_bounds':refuse(lambda:sem(Reader(sample(sym=FIRST+1)),ce,{})),
       'recursive_target_choice':refuse(lambda:DeltaPacked([5],[],0,ce).row('COMP_TARGET',0,1,[])),
       'statement_block_kind':refuse(lambda:DeltaPacked([1,0],[ (1,1,0,0,0,bytes(3)) ],0,ce).row(('statements',),0,1,[]))}
assert all(tests.values())
def main():
    old=Path(sys.argv[3]);prior=Path(sys.argv[4]);out=Path(sys.argv[5]);fixture=Path(sys.argv[6])
    assert sha(prior.read_bytes())=='c24682dc11cbc978e0807e6b9a8569b8168aefbfe822219fa849d89bbe5f2724'
    anchors=json.loads(prior.read_text());report={'synthetic':tests}
    for c,arms in PIN.items():
        report[c]={}
        for p in (old/'cache'/(c+'-xsh-receipts')).glob('*.whole.xshprep'):
            blob=p.read_bytes();ks=[k for k,h in arms.items() if h==sha(blob)];assert len(ks)==1;k=ks[0]
            print('start',c,k,flush=True);r=scan(blob,anchors[c][k],[str(old/'source'/c/k)]);report[c][k]=r
            print(c,k,r['roles'],r['semantic'],flush=True);out.write_text(json.dumps(report,indent=2)+'\n')
        assert set(report[c])=={'A','B'};a,b=report[c]['A'],report[c]['B']
        assert a['hits']==b['hits'] and a['anchors']==b['anchors'] and a['semantic']==b['semantic'] and a['packed_delta_counts']==b['packed_delta_counts']
    frozen=json.loads((fixture/'fixture-census.json').read_text());assert sha((fixture/'fixture-census.json').read_bytes())=='ce17bbaba9b11a7daf6f7ef96c2a838e0cdfdd735d1145e475cac83f4ac1d24a'
    report['fixture']={}
    for p in (fixture/'cache').glob('*.whole.xshprep'):
        blob=p.read_bytes();ks=[k for k,r in frozen.items() if r['image_sha']==sha(blob)];assert len(ks)==1;k=ks[0]
        r=scan(blob,frozen[k],[str(fixture/'trees'/'A'),str(fixture/'trees'/'B')]);report['fixture'][k]=r
        print('fixture',k,r['roles'],r['semantic'],flush=True);out.write_text(json.dumps(report,indent=2)+'\n')
    assert set(report['fixture'])=={'A','B'}
if __name__=='__main__':main()
