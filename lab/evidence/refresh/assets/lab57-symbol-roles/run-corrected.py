import collections,hashlib,json,struct,sys
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
# Reuse already frozen LAB48 locator definitions without its experiment entrypoint.
prior_source=Path(sys.argv[1]).read_text()
assert sha(prior_source.encode())=="a501098940a93c4fb1362602839dda84b36bcaedf5001c00c1c51d6541a6abf9"
NONE=2**32-1
exec(prior_source[prior_source.index('class Reader:'):prior_source.index('def word(')])
# prefix() calls string_index, defined in the frozen section.
PIN={'xts':{'A':'03721760c0f1cd75e94ee7e4247701fafbb4ca2914aff89025a75b8fb5e29cc9','B':'fee52716fcbbbef1f90ff7c1ce5ebae5898571217453121197a83826b55f143f'},'xld':{'A':'127d43e67d2100b4127d9ad0219d3e771aff4cae9cc5e1c605dab64eaf47c03b','B':'2653c29f09433659b2f8f2dc7ada547bace4316476d4e91672c30cac8c2d2e57'}}
FIRST=2099 # independently reconstructed from exact shipping ELF; see shipping-prefix.json
def symbol(w,n):
    if w<FIRST:return None
    i=w-FIRST
    if i>=n:raise ValueError('dynamic symbol bounds')
    return i
def fail(fn):
    try:fn()
    except (ValueError,UnicodeError):return True
    raise AssertionError('expected refusal')
def vectors(body,a,name,fmt):
    r=Reader(body);r.i=a[name][0];v=r.vec(fmt)
    if [a[name][1],a[name][2]]!=[len(v),r.i]:raise ValueError('vector endpoint '+name)
    return v
# Typed symbols in the ordinary Type codec. Unlike TypeTag's packed semantic
# table this is a u8 tag and recursive ordinary ImageCodec::Name.
def typ(r,emit,ctx,depth=0):
    if depth>100:raise ValueError('type depth')
    tag=r.select(55)
    def child():typ(r,emit,ctx,depth+1)
    def name(role):
        at=r.i;w=r.u();emit(w,at,role,ctx);return w
    def named_map(role,callback):
        n=r.count(5);seen=set()
        for _ in range(n):
            w=name(role)
            if w in seen:raise ValueError('duplicate type map name')
            seen.add(w);callback()
    def effects():
        if r.select(2):
            bits=r.u(1)
            if bits&~0x7f:raise ValueError('effect bits')
            n=r.count(9);seen=set()
            for _ in range(n):
                v=r.u(8);mask=r.u(1)
                if v==0 or v in seen or mask==0 or mask&~0x7f:raise ValueError('effect variable')
                seen.add(v)
    def sig():
        for _ in range(r.count(7)):
            name('Type.Callable.parameter');child();r.flag();r.flag()
        child();effects()
    def module_export():
        t=r.select(3)
        if t==0:child();r.flag()
        elif t==1:r.select(3);sig();r.flag()
        else:r.select(3);r.flag()
    if tag==0:r.select(5)
    elif tag==1:
        if r.u(8)==0:raise ValueError('type variable')
    elif tag in (16,18,19,41):child()
    elif tag in (17,24):child();child()
    elif tag==21:named_map('Type.Record.field',child)
    elif tag==22:named_map('Type.Module.export',module_export);r.flag()
    elif tag in (28,30,40):name({28:'Type.ErrorFamily.name',30:'Type.ErrorFacet.name',40:'Type.Tag.name'}[tag])
    elif tag==29:name('Type.ErrorVariant.family');name('Type.ErrorVariant.variant')
    elif tag==32:r.select(3)
    elif tag==42:
        for _ in range(r.count()):child()
    elif tag==43:r.select(3);sig()
    elif tag==44:
        if r.u(8)==0:raise ValueError('callable owner')
        r.u()
    elif tag==45:
        v=r.select(4)
        if v==2:name('Type.Validation.Nominal.name')
        if v==3:
            lo=int.from_bytes(r.take(8),'little',signed=True);hi=int.from_bytes(r.take(8),'little',signed=True)
            if lo>hi:raise ValueError('validation range')
        child()
    elif tag not in (2,3,4,5,6,7,8,9,10,11,12,13,14,15,20,23,25,26,27,31,33,34,35,36,37,38,39,46,47,48,49,50,51,52,53,54):raise ValueError('type')
# Shape walker consumes a complete selected row; it records symbol words, not
# other same-number operands. Block vectors are one-based, kind LIST (0).
class Packed:
    def __init__(self,extra,blocks,base,emit):
        self.extra=extra;self.blocks=blocks;self.base=base;self.emit=emit;self.budget=4*len(extra)+64
    def region(self,start,n):
        if not 0<=start<=len(self.extra) or not 0<=n<=len(self.extra)-start:raise ValueError('word bounds')
        self.budget-=n
        if self.budget<0:raise ValueError('word budget')
        return start,start+n
    def exact(self,spec,start,end,ctx,depth=0):
        if self.walk(spec,start,end,ctx,depth)!=end:raise ValueError('payload trailing')
    def walk(self,spec,p,end,ctx,depth=0):
        if depth>100:raise ValueError('shape depth')
        if isinstance(spec,tuple) and spec[0]=='seq':
            for s in spec[1:]:p=self.walk(s,p,end,ctx,depth+1)
            return p
        if p>=end:raise ValueError('payload short')
        w=self.extra[p];at=p;p+=1
        if spec=='raw':return p
        if isinstance(spec,str):self.emit(w,self.base+4*at,spec,ctx);return p
        k=spec[0]
        if k=='choice':
            if w not in spec[1]:raise ValueError('choice')
            return self.walk(spec[1][w],p,end,ctx,depth+1)
        if k=='repeat':
            if w>end-p:raise ValueError('repeat bound')
            for _ in range(w):p=self.walk(spec[1],p,end,ctx,depth+1)
            return p
        if k=='block':
            if w==0 or w>len(self.blocks):raise ValueError('block id')
            start,n,result,owner,flags,reserved=self.blocks[w-1]
            if reserved!=b'\0'*3 or flags&1!=0:raise ValueError('block kind')
            l,h=self.region(start,n);self.exact(('repeat',spec[1]),l,h,ctx,depth+1)
            return p
        raise ValueError('shape')
    def row(self,spec,left,right,ctx):
        lo,hi=self.region(left,right);self.exact(spec,lo,hi,ctx)
def S(*args):return ('seq',*args)
def C(*args):return ('choice',dict(enumerate(args)))
def B(s):return ('block',s)
def O(s):return C(S(),s)
def N(role):return role
R='raw';E=S();BOOL=C(E,E);KIND=C(E,E,E)
def q(role):return S(role+'.namespace',role+'.member')
# FunctionName choice 0 bare / 1 qualified; callable kind closed. Other
# operand IDs are deliberately raw. Roles derive from pinned schema macros.
INSTR={29:S(C('ExprFunctionRef.bare',q('ExprFunctionRef.qualified')),KIND),
       44:B(C(S('ExprRecord.field',R),R)),
       46:S(R,B(S(B('ExprRecordUpdate.field'),R,R)),R),
       52:S('ExprTag.type_name',R,B(R),O(R)),
       56:S(R,'ExprField.name',R),
       110:S(q('ExprExternalCall.function'),B(C(R,R,R)),R),
       121:S(R,'StmtAssignField.field',R,R,R),
       122:S(R,'StmtAssignFieldInt.field',R,R,R),
       160:S('ExprTargetVariant.variant',B('ExprTargetVariant.family')),
       161:S(R,'IntFieldSlot.field',R)}
PATTERN={3:S('PatternTagType.type_name',B('PatternTagType.variant')),
         4:B(S('PatternRecordTest.field',R)),
         6:S('PatternTagTest.type_name','PatternTagTest.variant',B(R)),
         7:S('PatternErrorTest.family','PatternErrorTest.variant',B(S('PatternErrorTest.field',R))),
         15:S('PatternFacet.facet',BOOL),
         16:S('PatternTag.type_name','PatternTag.variant',('repeat',O(R)))}
VALUE={11:B(S('ValueRecordVec.field',R)),17:S('ValueTag.type_name',O(R),R,B(R))}
EXPORT=S('DriverUse.export.name',('choice',{0:R,3:S(KIND,'DriverUse.callable.namespace'),4:S(KIND,'DriverUse.generic_callable.namespace')}))
DRIVER={1:S(R,O('DriverUse.alias'),B('DriverUse.path_component'),'DriverUse.namespace',B(EXPORT),R,R),
        4:S('DriverAssign.target',R,R,R,R)}
def scan(blob,mid,roots):
    src,syms,body=headers(blob);prefix_end,a,_=prefix(body,len(src))
    if prefix_end!=mid['prefix_end']:raise ValueError('prefix endpoint')
    hits=[];allref=collections.Counter();decoded=collections.Counter()
    fixture_roles=[];rootids={i for i,v in enumerate(syms) if any(v.startswith(root+'/') for root in roots)}
    def nrm(txt):
        for root in roots:txt=txt.replace(root,'<ROOT>')
        return txt
    def emit(w,offset,role,ctx):
        i=symbol(w,len(syms));allref[role]+=1
        if len(src)<5 and role in ('DriverUse.namespace','DriverUse.generic_callable.namespace','DriverUse.export.name') and i is not None:
            fixture_roles.append([role,w,i,nrm(syms[i])])
        if i in rootids:
            txt=syms[i]
            if role in ('DriverUse.callable.namespace','DriverUse.generic_callable.namespace','ExprFunctionRef.qualified.namespace','ExprExternalCall.function.namespace'):
                if not txt.endswith('.xsh'):raise ValueError('physical namespace not a module source')
            if role in ('ExprTag.type_name','PatternTagType.type_name','PatternTagTest.type_name','PatternTag.type_name','PatternErrorTest.family','Type.Tag.name','Type.ErrorFamily.name','Type.ErrorVariant.family','Type.Validation.Nominal.name'):
                if '.xsh.' not in txt:raise ValueError('nominal family/type not qualified by source module')
        if i in rootids:hits.append({'index':i,'word':w,'text':nrm(syms[i]),'offset':offset,'role':role,'row':ctx})
    for f,shape,dat in [('tags',INSTR,'data'),('patterns',PATTERN,'pattern_data'),('values',VALUE,'value_data')]:
        tags=vectors(body,a,f,'B');rows=vectors(body,a,dat,'II')
        if len(tags)!=len(rows):raise ValueError('row count')
        extra=[v[0] for v in vectors(body,a,'extra','I')]
        blocks=vectors(body,a,'blocks','4IB3s')
        p=Packed(extra,blocks,a['extra'][0]+4,emit)
        for j,((tag,),row) in enumerate(zip(tags,rows)):
            if tag in shape:
                p.row(shape[tag],*row,[f,j,tag]);decoded[f+':'+str(tag)]+=1
    p=Packed(extra,blocks,a['extra'][0]+4,emit)
    for j,row in enumerate(vectors(body,a,'driver_steps','11IB3s')):
        tag=row[11]
        if tag in DRIVER:p.row(DRIVER[tag],*row[:2],['driver_steps',j,tag]);decoded['driver_steps:'+str(tag)]+=1
    # Direct ImageCodec::Name fields of checked/declared variant and nested fields.
    for section in ('checked_pattern_variants','declared_pattern_variants'):
        r=Reader(body);r.i=a[section][0];n=r.count(13)
        for j in range(n):
            tag=r.select(2)
            for role in ('owner','variant'):
                at=r.i;emit(r.u(),at,section+'.'+('tag' if tag==0 else 'error')+'.'+role,[section,j])
            for k in range(r.count(5)):
                if r.flag():
                    at=r.i;emit(r.u(),at,section+'.field_name',[section,j,k])
                r.u()
        if [n,r.i]!=a[section][1:]:raise ValueError('variant section endpoint')
        decoded[section]=n
    ma=mid['middle_anchors']
    section='schema_identities';r=Reader(body);r.i=ma[section][0];n=r.count(6);last=-1
    for _ in range(n):
        df=r.u()
        if df<=last or df==NONE:raise ValueError('schema definition order')
        last=df
        if r.flag():r.text()
        at=r.i;emit(r.u(),at,'SchemaIdentity.declaration',[section,df]);kind=r.select(3)
        if kind in (0,2):typ(r,emit,[section,df])
        if kind==2:r.text();r.flag()
    if [n,r.i]!=ma[section][1:]:raise ValueError('schema section endpoint')
    decoded[section]=n
    # Typed Name defaults in FullSchemeSchemaExpectation, and map keys in
    # FullSchemeSchemaDefinition. Other raw u32 fields often string IDs.
    section='scheme_schema_expectations';r.i=ma[section][0];n=r.count()
    for j in range(n):
        r.take(20) # two IrRange and constructor instruction
        for _ in range(2):
            if r.flag():r.u()
        r.take(20) # five u32 from ground_parameter_slot through constructor_template
        for k in range(r.count(4)):
            at=r.i;emit(r.u(),at,'FullSchemeSchemaExpectation.constructor_default',[section,j,k])
    if [n,r.i]!=ma[section][1:]:raise ValueError('expectation endpoint')
    decoded[section]=n
    section='scheme_schema_definitions';r.i=ma[section][0];n=r.count()
    for j in range(n):
        df=r.u()
        for _ in range(r.count(20)):
            r.take(16);r.flag();r.u(1);r.select(2);r.select(4)
        r.take(8)
        seen=set()
        for k in range(r.count(8)):
            at=r.i;w=r.u()
            if w in seen:raise ValueError('duplicate default name')
            seen.add(w);emit(w,at,'FullSchemeSchemaDefinition.default_key',[section,j,df,k]);r.u()
    if [n,r.i]!=ma[section][1:]:raise ValueError('definition endpoint')
    decoded[section]=n
    seen={h['index'] for h in hits}
    # Multiple row references to a shared block are intentionally recorded,
    # distinct physical positions separately.
    roles=collections.Counter(h['role'] for h in hits)
    return {'image_sha':sha(blob),'root_symbols':len(rootids),'identified':len(seen),'unknown':[{'index':i,'text':nrm(syms[i])} for i in sorted(rootids-seen)],
            'roles':dict(roles),'unique_word_positions':len({h['offset'] for h in hits}),'all_role_ref_counts':dict(allref),'decoded_rows':dict(decoded),'fixture_roles':fixture_roles,'hits':sorted(hits,key=lambda h:(h['offset'],h['role'],h['row']))}
# Independent synthetic typed controls; raw integer same word must not count.
x=[];P=Packed([FIRST,FIRST,0],[],0,lambda w,o,role,c:x.append((w,o,role)))
P.row(S(R,'symbol',BOOL),0,3,['synthetic']);assert x==[(FIRST,4,'symbol')]
controls={'first_last':symbol(FIRST,2)==0 and symbol(FIRST+1,2)==1,
 'preloaded':symbol(FIRST-1,2) is None,'out_of_range':fail(lambda:symbol(FIRST+2,2)),'max':fail(lambda:symbol(NONE,2)),
 'raw_collision_not_symbol':len(x)==1,'short':fail(lambda:P.row(S(R,R),0,1,[])),
 'choice':fail(lambda:P.row(BOOL,0,1,[])),'bad_block':fail(lambda:P.row(B(R),0,1,[])),
 'trailing':fail(lambda:P.row(R,0,2,[])),'truncated_type':fail(lambda:typ(Reader(bytes([28])),lambda *a:None,[]))}
assert all(controls.values())
def main():
    old=Path(sys.argv[2]);prev=Path(sys.argv[3]);out=Path(sys.argv[4])
    assert sha(prev.read_bytes())=='c24682dc11cbc978e0807e6b9a8569b8168aefbfe822219fa849d89bbe5f2724'
    anchor=json.loads(prev.read_text());report={'synthetic':controls}
    for case,arms in PIN.items():
        report[case]={}
        for path in (old/'cache'/(case+'-xsh-receipts')).glob('*.whole.xshprep'):
            blob=path.read_bytes();matches=[k for k,h in arms.items() if sha(blob)==h];assert len(matches)==1
            k=matches[0];row=scan(blob,anchor[case][k],[str(old/'source'/case/k)])
            assert row['root_symbols']=={'xts':93,'xld':161}[case]
            report[case][k]=row
            print(case,k,'identified',row['identified'],'root',row['root_symbols'],'refs',len(row['hits']),'roles',row['roles'],flush=True)
            out.write_text(json.dumps(report,indent=2)+'\n')
        assert set(report[case])=={'A','B'}
        a,b=report[case]['A'],report[case]['B']
        assert a['hits']==b['hits'] and a['unknown']==b['unknown'] and a['decoded_rows']==b['decoded_rows']
    # Reuse already frozen actual LAB48 nominal fixture, hash-check against its census.
    fixture=Path(sys.argv[5]);frozen=json.loads((fixture/'fixture-census.json').read_text())
    assert sha((fixture/'fixture-census.json').read_bytes())=='ce17bbaba9b11a7daf6f7ef96c2a838e0cdfdd735d1145e475cac83f4ac1d24a'
    report['fixture']={}
    for path in (fixture/'cache').glob('*.whole.xshprep'):
        blob=path.read_bytes();ks=[k for k,r in frozen.items() if r['image_sha']==sha(blob)];assert len(ks)==1;k=ks[0]
        row=scan(blob,frozen[k],[str(fixture/'trees'/'A'),str(fixture/'trees'/'B')])
        report['fixture'][k]=row;print('fixture',k,row['identified'],row['root_symbols'],row['roles'],flush=True)
        out.write_text(json.dumps(report,indent=2)+'\n')
    assert set(report['fixture'])=={'A','B'}
    for row in report['fixture'].values():
        observed=[h for h in row['hits'] if h['role']=='DriverUse.generic_callable.namespace']
        assert sorted(row['fixture_roles'])==sorted([['DriverUse.namespace',2106,7,'helper'],['DriverUse.export.name',2108,9,'make'],['DriverUse.export.name',2109,10,'package'],['DriverUse.generic_callable.namespace',2099,0,'<ROOT>/helper.xsh'],['DriverUse.generic_callable.namespace',2099,0,'<ROOT>/helper.xsh']])
        assert len(observed)==2 and all(h['index']==0 and h['word']==FIRST and h['text']=='<ROOT>/helper.xsh' for h in observed)
if __name__=='__main__':main()
