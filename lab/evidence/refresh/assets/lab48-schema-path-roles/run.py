import collections, hashlib, json, os, re, struct, subprocess, sys, time
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve(); XSH=Path(sys.argv[2]).resolve(); OLD=Path(sys.argv[3]).resolve()
ROOT.mkdir(mode=0o700,parents=True,exist_ok=False); begin=time.monotonic()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(XSH.read_bytes())=="67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d"
PIN={'xts':{'A':'03721760c0f1cd75e94ee7e4247701fafbb4ca2914aff89025a75b8fb5e29cc9','B':'fee52716fcbbbef1f90ff7c1ce5ebae5898571217453121197a83826b55f143f'},
     'xld':{'A':'127d43e67d2100b4127d9ad0219d3e771aff4cae9cc5e1c605dab64eaf47c03b','B':'2653c29f09433659b2f8f2dc7ada547bace4316476d4e91672c30cac8c2d2e57'}}
NONE=2**32-1
def save(name,value):(ROOT/(name+'.json')).write_text(json.dumps(value,indent=2)+"\n")
class Reader:
    def __init__(self,b):self.b=b;self.i=0
    def take(self,n):
        if not 0<=n<=len(self.b)-self.i:raise ValueError('bounds')
        x=self.b[self.i:self.i+n];self.i+=n;return x
    def u(self,n=4):return int.from_bytes(self.take(n),'little')
    def count(self,minimum=1):
        n=self.u()
        if n>2_000_000 or n*minimum>len(self.b)-self.i:raise ValueError('count')
        return n
    def raw(self,n=4):return self.take(self.u(n))
    def text(self):return self.raw().decode('utf8')
    def flag(self):
        x=self.u(1)
        if x not in (0,1):raise ValueError('option/bool')
        return bool(x)
    def select(self,limit):
        x=self.u(1)
        if x>=limit:raise ValueError('enum')
        return x
    def vec(self,fmt):
        codec=struct.Struct('<'+fmt);n=self.count(codec.size)
        return list(codec.iter_unpack(self.take(n*codec.size)))
    def skipvec(self,width):
        n=self.count(width);self.take(n*width);return n
def envelope(b,tag='whole'):
    if len(b)>=64*1024*1024:raise ValueError('size')
    r=Reader(b)
    if r.take(8)!=b'XSHPREP1':raise ValueError('magic')
    identifier=r.raw(8);key=r.take(32)
    if r.raw(8).decode()!=tag:raise ValueError('tag')
    payload=r.raw(8);r.take(32)
    if r.i!=len(b):raise ValueError('trailing')
    return payload
def headers(b):
    r=Reader(envelope(b))
    if r.take(8)!=b'XSHIMG08':raise ValueError('image magic')
    n=r.count(36);sources=[(r.text(),r.take(32).hex()) for _ in range(n)]
    n=r.count(4);symbols=[r.text() for _ in range(n)]
    if symbols!=sorted(set(symbols)):raise ValueError('symbols')
    return sources,symbols,r.b[r.i:]
def string_index(raw):
    if raw==NONE:return None
    if not 1<=raw<NONE:raise ValueError('invalid one-based IrStringId')
    return raw-1
def prefix(body,source_count):
    r=Reader(body);anchors={};refs=collections.defaultdict(collections.Counter)
    def record(role,raw):
        idx=string_index(raw)
        if idx is not None:refs[idx][role]+=1
    def span():
        sid=r.u();lo=r.u(8);hi=r.u(8)
        if sid>=source_count or hi<lo:raise ValueError('span')
    def v(name,fmt):
        at=r.i;rows=r.vec(fmt);anchors[name]=[at,len(rows),r.i];return rows
    def skip(name,width):
        at=r.i;n=r.skipvec(width);anchors[name]=[at,n,r.i];return n
    at=r.i;n=r.count(20)
    for _ in range(n):span()
    anchors['function_definition_spans']=[at,n,r.i]
    at=r.i;n=r.count(1)
    for _ in range(n):
        if r.flag():span()
    anchors['statement_spans']=[at,n,r.i]
    if r.u()>=source_count:raise ValueError('source id')
    tags=v('tags','B')
    for name in ['resource_transfers','checked_call_target_required']:
        flags=v(name,'B')
        if any(x[0] not in (0,1) for x in flags):raise ValueError('bool vector')
    data=v('data','II');extra=[x[0] for x in v('extra','I')]
    skip('patterns',1);skip('pattern_data',8);skip('stages',1);skip('stage_data',8)
    values=v('values','B');vdata=v('value_data','II')
    if len(tags)!=len(data) or len(values)!=len(vdata):raise ValueError('tag/data count')
    def extra_slice(start,n):
        if not 0<=start<=len(extra) or not 0<=n<=len(extra)-start:raise ValueError('payload bounds')
        return extra[start:start+n]
    for tag,row in zip(tags,data):
        if tag[0]==24:
            x=extra_slice(*row)
            if len(x)!=1:raise ValueError('ExprStr shape')
            record('ExprStr.literal',x[0])
    for tag,row in zip(values,vdata):
        if tag[0]==6:
            x=extra_slice(*row)
            if len(x)!=1:raise ValueError('ValueStr shape')
            record('FullValueTag.Str.literal',x[0])
    skip('blocks',20)
    steps=v('driver_steps','11IB3s')
    for row in steps:
        tag=row[11]
        if tag>=10 or row[12]!=b'\0'*3:raise ValueError('driver tag/reserved')
        if tag==1:
            x=extra_slice(row[0],row[1])
            if not x:raise ValueError('Use empty')
            record('DriverUse.key',x[0])
    slots=v('driver_slots','4IB3s')
    for name,ty,slot,binding,flags,res in slots:
        if res!=b'\0'*3:raise ValueError('slot reserved')
        record('DriverSlot.name',name)
    skip('driver_writers',8)
    sync=v('driver_sync','2IB3s')
    for name,ty,flags,res in sync:
        if res!=b'\0'*3:raise ValueError('sync reserved')
        record('DriverSync.name',name)
    skip('driver_regions',20)
    programs=v('driver_programs','6I')
    for row in programs:record('DriverProgram.owner',row[5])
    bindings=v('binding_identities','3IB3s')
    for name,loc,owner,flags,res in bindings:
        if flags&~3 or res!=b'\0'*3:raise ValueError('binding metadata')
        record('BindingIdentity.name',name);record('BindingIdentity.owner',owner)
    r.u() # driver_root
    at=r.i;n=r.count(45)
    for _ in range(n):
        record('FullFunction.name',r.u());r.select(2);r.u();r.take(36)
    anchors['functions']=[at,n,r.i]
    skip('slot_type_facts',4)
    at=r.i;n=r.count(9)
    for _ in range(n):
        r.take(8);p=r.select(3)
        if p==0:
            if r.flag():
                kind=r.select(2);r.take(4 if kind==0 else 8);r.select(3)
        else:
            owner=r.select(2);r.take(4 if owner==0 else 8)
    anchors['checked_expr_types']=[at,n,r.i]
    skip('checked_call_targets',8)
    for name in ('checked_pattern_variants','declared_pattern_variants'):
        at=r.i;n=r.count(13)
        for _ in range(n):
            r.select(2);r.take(8);m=r.count(5)
            for _ in range(m):
                if r.flag():r.u()
                r.u()
        anchors[name]=[at,n,r.i]
    skip('function_instruction_starts',4)
    meta=v('function_metadata','IBB2s')
    for owner,flags,kind,res in meta:
        if kind>=3 or res!=b'\0'*2:raise ValueError('function metadata')
        record('FunctionMetadata.owner',owner)
    return r.i,anchors,refs
def word(b,at):
    if at<0 or at+4>len(b):raise ValueError('u32 bounds')
    return struct.unpack_from('<I',b,at)[0]
def parse_pool(body,start,strings):
    n=word(body,start)
    if n>250000:raise ValueError('pool count')
    end=start+4+8*n
    size=word(body,end);blob_start=end+4;blob_end=blob_start+size
    if blob_end>len(body):raise ValueError('pool data bounds')
    rows=list(struct.iter_unpack('<II',body[start+4:end]))
    items=[];expected=0;seen=set()
    for at,length in rows:
        if at!=expected or length>size-at:raise ValueError('noncontiguous/overlapping pool')
        s=body[blob_start+at:blob_start+at+length]
        if strings:s.decode('utf8')
        if s in seen:raise ValueError('duplicate pool bytes')
        seen.add(s);items.append(s);expected+=length
    if expected!=size:raise ValueError('pool coverage')
    return rows,items,blob_start,blob_end
def offsets(body,prefix):
    at=0;out=[]
    while (i:=body.find(prefix,at))>=0:out.append(i);at=i+len(prefix)
    return out
def validate_refs(items,refs,sources,roots,min_anchor_ids=2):
    if not refs or max(refs)>=len(items):raise ValueError('reference range')
    known=set(n.encode() for n,_ in sources);local={}
    metadata={'DriverUse.key','FunctionMetadata.owner','BindingIdentity.owner','DriverProgram.owner'}
    for index,roles in refs.items():
        if not any(items[index].startswith(root+b'/') for root in roots):continue
        if roles['DriverUse.key'] and items[index] not in known:raise ValueError('root Use key not a known source')
        if items[index] not in known:continue
        selected={r:n for r,n in roles.items() if r in metadata}
        if selected:local[index]=selected
    sites=sum(sum(role.values()) for role in local.values())
    if len(local)<min_anchor_ids or sites<2:raise ValueError('insufficient typed source-owner anchors')
    return local
def locate_pool(body,start,root_offsets,refs,sources,roots,min_anchor_ids=2):
    # Structural search only; never called on a newly synthesized image. Bound search
    # to after fully decoded prefix and before last known occurrence.
    if not root_offsets:raise ValueError('no root bytes')
    mx=max(refs);limit=max(root_offsets)+1;pos=start+4;candidates=[];diagnostics=collections.Counter();sample=[]
    while pos<limit:
        if time.monotonic()-begin>350:raise TimeoutError('budget')
        p=body.find(b'\0\0\0\0',pos,limit+4)
        if p<0:break
        pos=p+1;at=p-4;diagnostics['zero_window']+=1
        if at<start:continue
        n=word(body,at)
        if not mx<n<=250000:continue
        diagnostics['count']+=1
        end=p+8*n
        if end+4>len(body) or n<2:continue
        diagnostics['count_bounds']+=1
        size=word(body,end);bst=end+4;ben=bst+size
        if ben>len(body) or not any(bst<=o<ben for o in root_offsets):continue
        diagnostics['root_range']+=1
        # Cheap independent contiguous-end checks before decoding the full range table.
        if word(body,p+4)!=word(body,p+8):continue
        diagnostics['first_contiguous']+=1
        if word(body,end-8)+word(body,end-4)!=size:continue
        diagnostics['last_contiguous']+=1
        try:
            rows,items,a,b=parse_pool(body,at,True)
            diagnostics['string_pool_decoded']+=1
            if len(sample)<10:sample.append({'at':at,'count':len(items),'start':a,'end':b,'root_strings':sum(any(root in x for root in roots) for x in items)})
            _,_,byte_start,byte_end=parse_pool(body,b,False)
            diagnostics['byte_pool_decoded']+=1
            owner_anchors=validate_refs(items,refs,sources,roots,min_anchor_ids)
            diagnostics['refs_valid']+=1
        except (ValueError,UnicodeError) as exc:
            diagnostics['rejected:'+str(exc)[:80]]+=1;continue
        candidates.append((at,rows,items,a,b,byte_start,byte_end,owner_anchors))
    save('discovery-diagnostic',{'prefix_end':start,'max_ref':mx,'ref_ids':len(refs),'root_offset_range':[min(root_offsets),max(root_offsets)],'filter_counts':dict(diagnostics),'sample':sample,'accepted_candidates':len(candidates)})
    if len(candidates)!=1:raise ValueError('ambiguous or absent structural pool: '+str(len(candidates)))
    return candidates[0]
def classify(b,roots,label,expected_sha=None):
    if expected_sha is not None and sha(b)!=expected_sha:raise ValueError('image identity')
    sources,symbols,body=headers(b);pref_end,anchors,refs=prefix(body,len(sources))
    root_offsets=sorted(set(i for root in roots for i in offsets(body,root)))
    save('prefix-diagnostic',{'label':label,'prefix_end':pref_end,'anchors':anchors,'min_ref':min(refs),'max_ref':max(refs),'root_offsets':len(root_offsets),'ref_ids':len(refs),'role_counts':dict(sum((collections.Counter(v) for v in refs.values()),collections.Counter()))})
    pool,rows,items,blob_start,blob_end,bs,be,owner_anchors=locate_pool(body,pref_end,root_offsets,refs,sources,roots,1 if label.startswith('collision-') else 2)
    known=set(n.encode() for n,_ in sources)
    def norm(v):
        for i,root in enumerate(roots):v=v.replace(root,b'<root'+str(i).encode()+b'>')
        return v.decode('utf8','replace')
    unknown=[]
    for root in roots:
        for o in offsets(body,root):
            try:
                size=word(body,o-4)
                if not len(root)<=size<=4096 or o+size>len(body):raise ValueError('len')
                name=body[o:o+size];name.decode('utf8')
                if name in known:continue
            except (ValueError,UnicodeError):pass
            unknown.append((root,o))
    classes=collections.Counter();entries=[];role_totals=collections.Counter()
    for root,o in unknown:
        found=[(i,at,n) for i,(at,n) in enumerate(rows) if blob_start+at<=o and o+len(root)<=blob_start+at+n]
        if len(found)!=1:
            entries.append({'body_offset':o,'class':'outside_string_pool_or_ambiguous'});classes['outside_string_pool_or_ambiguous']+=1;continue
        i,at,n=found[0];roles=dict(refs[i]);role_totals.update(roles)
        kind='pool_with_typed_ref' if roles else 'pool_without_decoded_ref'
        classes[kind]+=1
        entries.append({'body_offset':o,'string_id':i,'in_row_offset':o-(blob_start+at),'row_length':n,'normalized_text':norm(items[i]),'known_source_name':items[i] in known,'roles':roles,'class':kind})
    # All exact decoded role references (including known source-like raw pool values);
    # separate unique IDs from path offset counts, no exclusivity claim.
    path_ids=[]
    for i,item in enumerate(items):
        if not any(root in item for root in roots):continue
        roles=dict(refs[i]);path_ids.append({'id':i,'text':norm(item),'roles':roles,
                          'metadata_and_literal_observed':bool(any('literal' in r for r in roles) and any('literal' not in r for r in roles))})
    report={'label':label,'image_sha':sha(b),'payload_after_headers_sha':sha(body),'source_count':len(sources),'symbol_count':len(symbols),
            'prefix_end':pref_end,'anchors':anchors,'root_source_metadata_anchors':[{ 'id':i,'normalized_text':norm(items[i]),'roles':r} for i,r in sorted(owner_anchors.items())],'decoded_ref_count':sum(sum(v.values()) for v in refs.values()),
            'pool_offset':pool,'pool_count':len(rows),'string_blob_start':blob_start,'string_blob_end':blob_end,
            'byte_blob_start':bs,'byte_blob_end':be,'pool_strictly_structural_not_full_decoder':True,
            'previously_unknown_count':len(unknown),'class_counts':dict(classes),'role_reference_counts_over_occurrences':dict(role_totals),
            'entries':entries,'all_path_bearing_pool_ids':path_ids}
    return report,body
# Exact typed variable-middle decoder. Descriptor widths are wire, never native sizeof.
import dataclasses
PRIOR=Path(sys.argv[4]).resolve()
assert sha(PRIOR.read_bytes())=="44f9b2c3d5501dcb107e0b650bd208c6b51ff2c0b11305109ef72cc4175a10b3"
prior=json.loads(PRIOR.read_text())
# Primitive encodings: u32=U, u64/i64=Q, u8=Y, bool=B, IrRange=R; enum E uses u8.
def E(*variants):return ('enum',variants)
def O(spec):return ('option',spec)
def V(spec):return ('vec',spec)
def M(a,b):return ('map',a,b)
def S(*fields):return ('seq',fields)
def Z(n):return ('zero',n)
def K(n):return ('tag',n)
U='U';Q='Q';Y='Y';B='B';R='R'
Effect=S(R,R,B,Z(3))
Instantiation=S(*([R]*9))
TypeParameter=S(U,U,U,U,B,Y,K(2),K(4))
Boundary=E(S(),U,U,S(U,U),S(),S())
SealedSignature=E(K(7),K(6),*[S() for _ in range(12)],K(9),S())
MethodKind=E(Y,'H','H')
GuardEffects=S(Effect,Effect)
GuardOutput=S(U,U,U,U,B)
SchemaExpectation=S(R,R,U,O(U),O(U),U,U,U,U,U,V(U))
DESCRIPTORS=[
 ('function_return_schemas',O(U)),('function_parameter_schemas',V(O(U))),
 ('schemes',S(R,R,R,R,U,O(U),Effect,*([R]*8),K(3),B,B,Z(3))),
 ('scheme_types',S(U,U,R,K(13),Z(3))),
 ('scheme_callable_monotypes',S(R,U,O(U),Effect,K(3),Z(3))),
 ('scheme_callable_values',S(U,R)),('scheme_callable_targets',S(U,R,R,R)),
 ('scheme_callable_binders',U),('scheme_callable_calls',S(U,U)),
 ('value_materializations',S(U,U,U,U)),('materialization_nodes',S(K(7),Z(3),R,U)),
 ('materialization_edges',S(U,U)),('materialization_leaves',S(U,Instantiation)),
 ('scheme_callable_parameters',S(U,U,O(U),Y,Z(3))),('scheme_fields',S(U,U)),
 ('scheme_children',U),('scheme_type_parameters',TypeParameter),('scheme_row_parameters',S(U,U,R)),
 ('scheme_row_lacks',U),('scheme_params',S(U,O(U))),('scheme_validations',S(U,Q,Q,K(4),Z(7))),
 ('scheme_effects',K(7)),('scheme_effect_parameters',S(U,U)),('scheme_effect_terms',S(U,Y,Z(3))),
 ('scheme_effect_predicates',E(S(Effect,Effect),S(Effect,Effect),S(Effect,Effect),S(Effect,Y))),
 ('scheme_applications',E(S(U,U,Effect,R,R,K(2)),S(R,R))),
 ('scheme_operations',E(S(U,U,U,R),S(K(7),U),S(U,U,U),S(U,U,U,K(5)),S(U,U,U,E(S(),U),U),S(U,U,U),S(U,U),S(U,U,K(4)),S(U,U,R),S(U,U),S(U,U),S(U,U))),
 ('scheme_methods',S(MethodKind,U,R,R,U)),
 ('call_guard_bindings',E(Instantiation,Instantiation,S(),U,S())),
 ('scheme_guard_reads',S(U,U,U)),
 ('scheme_guards',S(*([U]*10),*([R]*10),O(GuardEffects),O(GuardOutput))),
 ('scheme_guard_calls',S(U,U,U,K(2),E(U,U))),
 ('scheme_method_slots',U),('scheme_method_arguments',U),
 ('call_operation_bindings',E(SealedSignature,U)),('call_method_bindings',E(U,U,U)),
 ('call_wrapper_bindings',E(K(5),U)),
 ('wrapper_contributions',E(*([U]*8))),('wrapper_captures',S(R,B,Z(3))),
 ('wrapper_completions',R),('wrapper_handlers',S(U,U)),
 ('wrapper_fields',S(U,Boundary,Effect)),('wrapper_key_validations',Boundary),
 ('scheme_wrappers',E(S(U,U,U),S(U,U,U),S(U,U,U),S(U,U),S(U,U),S(U,U,U),S(U,U))),
 ('scheme_application_arguments',S(U,E(S(),U,S()))),('scheme_proc_returns',S(U,R)),
 ('call_application_bindings',E(S(R,R),U)),('call_application_slots',U),
 ('scheme_application_calls',S(U,U)),('scheme_application_returns',S(U,U,U,U)),
 ('call_effect_arguments',S(U,Effect)),
 ('scheme_schema_expectations',SchemaExpectation),('requirement_schema_roots',S(U,U))]
AFTER=[
 ('scheme_schema_instances',S(U,R)),('scheme_schema_definitions',S(U,V(TypeParameter),U,U,M(U,U))),
 ('scheme_schema_arguments',U),('scheme_schema_children',S(K(10),Z(3),U,U)),
 ('call_instantiations',S(U,Instantiation)),('call_type_arguments',S(U,U)),('call_row_arguments',S(U,R,U)),
 ('call_row_fields',S(U,U)),('scheme_body_facts',S(U,U,E(*([U]*12),S(),S(),S(),S(),U))),
 ('params',S(U,Y,Z(3))),('param_cold',S(U,U,U)),('captures',S(U,U,U,U,U,U)),('validations',S(U,U))]
def d(r,spec,depth=0):
    if depth>100:raise ValueError('wire depth')
    if spec==U:return r.u()
    if spec==Q:return r.u(8)
    if spec==Y:return r.u(1)
    if spec=='H':return r.u(2)
    if spec==B:return r.flag()
    if spec==R:return (r.u(),r.u())
    op,args=spec[0],spec[1:]
    if op=='enum':return d(r,args[0][r.select(len(args[0]))],depth+1)
    if op=='option':return d(r,args[0],depth+1) if r.flag() else None
    if op=='vec':
        n=r.count();return [d(r,args[0],depth+1) for _ in range(n)]
    if op=='seq':return tuple(d(r,x,depth+1) for x in args[0])
    if op=='zero':
        n=args[0];x=r.take(n)
        if x!=bytes(n):raise ValueError('nonzero reserved')
        return x
    if op=='tag':return r.select(args[0])
    if op=='map':
        n=r.count();seen=set()
        for _ in range(n):
            k=d(r,args[0],depth+1)
            if k in seen:raise ValueError('duplicate map key')
            seen.add(k);d(r,args[1],depth+1)
        return len(seen)
    raise ValueError('unknown wire descriptor '+str(spec))
# Type strings are in source grammar, not host decoder guesses.
def typ(r,depth=0):
    if depth>100:raise ValueError('type depth')
    tag=r.select(55)
    def child():typ(r,depth+1)
    def named_map(callback):
        n=r.count(5);seen=set()
        for _ in range(n):
            name=r.u()
            if name in seen:raise ValueError('duplicate type map name')
            seen.add(name);callback()
    def callable_sig():
        n=r.count(7)
        for _ in range(n):r.u();child();r.flag();r.flag()
        child();effects()
    def effects():
        mode=r.select(2)
        if mode:
            bits=r.u(1)
            if bits&~0x7f:raise ValueError('effect bits')
            n=r.count(9);seen=set()
            for _ in range(n):
                v=r.u(8);mask=r.u(1)
                if v==0 or v in seen or mask==0 or mask&~0x7f:raise ValueError('effect variable')
                seen.add(v)
    def module_export():
        id=r.select(3)
        if id==0:child();r.flag()
        elif id==1:r.select(3);callable_sig();r.flag()
        else:r.select(3);r.flag()
    if tag==0:r.select(5) # BuiltinTypeParameter has Receiver/Element/Key/Value/Error
    elif tag==1:
        if r.u(8)==0:raise ValueError('type variable')
    elif tag in (16,18,19,41):child()
    elif tag in (17,24):child();child()
    elif tag==21:named_map(child)
    elif tag==22:named_map(module_export);r.flag()
    elif tag in (28,30,40):r.u()
    elif tag==29:r.take(8)
    elif tag==32:r.select(3)
    elif tag==42:
        for _ in range(r.count()):child()
    elif tag==43:r.select(3);callable_sig()
    elif tag==44:
        if r.u(8)==0:raise ValueError('callable owner')
        r.u()
    elif tag==45:
        val=r.select(4)
        if val==2:r.u()
        if val==3:
            lo=int.from_bytes(r.take(8),'little',signed=True);hi=int.from_bytes(r.take(8),'little',signed=True)
            if lo>hi:raise ValueError('validation range')
        child()
    elif tag in (2,3,4,5,6,7,8,9,10,11,12,13,14,15,20,23,25,26,27,31,33,34,35,36,37,38,39,46,47,48,49,50,51,52,53,54):pass
    else:raise ValueError('unsupported Type '+str(tag))
# Exact canonical_defaults tagged byte grammar. Returns typed span ranges, not rewritten content.
def defaults_roles(raw,base):
    i=0;out=[]
    def take(n):
        nonlocal i
        if not 0<=n<=len(raw)-i:raise ValueError('default bounds')
        x=raw[i:i+n];i+=n;return x
    def number(term,signed=False):
        nonlocal i
        j=raw.find(term,i)
        if j<0:raise ValueError('default missing delimiter')
        v=raw[i:j];i=j+1
        if not v or (v[0:1]==b'-' and (not signed or len(v)==1)):raise ValueError('default number')
        digits=v[1:] if v[0:1]==b'-' else v
        if not digits.isdigit() or len(digits)>24:raise ValueError('default number')
        return int(v)
    def text(role,hexbytes=False):
        n=number(b':')
        if n<0 or n>len(raw):raise ValueError('default length')
        start=i;x=take(n*2 if hexbytes else n)
        if hexbytes:
            if any(c not in b'0123456789abcdef' for c in x):raise ValueError('default hex')
        else:x.decode('utf8')
        out.append((role,base+start,len(x),x))
    def expect(ch):
        if take(1)!=ch:raise ValueError('default tag')
    def count():
        n=number(b';')
        if not 0<=n<=100000 or n>len(raw)-i:raise ValueError('default collection count')
        return n
    def key(depth):
        tag=take(1)
        if tag==b's':text('canonical_defaults.map_key_literal')
        elif tag in (b'i',b'd'):number(b';',True)
        elif tag==b'b':
            if number(b';') not in (0,1):raise ValueError('default key bool')
        elif tag in (b'y',b'p'):text('canonical_defaults.map_key_bytes',True)
        else:raise ValueError('default key')
    def value(depth):
        if depth>100:raise ValueError('default depth')
        tag=take(1)
        if tag in (b'n',b'e'):return
        if tag==b'b':
            if number(b';') not in (0,1):raise ValueError('default bool')
        elif tag in (b'i',b'd'):number(b';',True)
        elif tag==b'f':number(b';')
        elif tag in (b's',b'p',b'r'):text({b's':'canonical_defaults.string_literal',b'p':'canonical_defaults.path_literal',b'r':'canonical_defaults.regex_literal'}[tag])
        elif tag==b'y':text('canonical_defaults.bytes_literal',True)
        elif tag==b't':
            text('canonical_defaults.nominal_family');expect(b'v');text('canonical_defaults.variant')
            for _ in range(count()):value(depth+1)
        elif tag==b'm':
            for _ in range(count()):key(depth+1);value(depth+1)
        elif tag==b'l':
            for _ in range(count()):value(depth+1)
        elif tag==b'c':
            for _ in range(count()):expect(b'k');text('canonical_defaults.field_name');value(depth+1)
        elif tag==b'S':
            for _ in range(count()):key(depth+1)
        else:raise ValueError('default unknown value tag '+repr(tag))
    while i<len(raw):
        expect(b'k');text('canonical_defaults.field_name');value(0)
    return out
def middle(body,start,expected_pool=None):
    r=Reader(body);r.i=start;anchors={};ranges=[];schemas=[]
    def field(name,spec):
        at=r.i;n=r.count()
        for _ in range(n):d(r,spec)
        anchors[name]=[at,n,r.i]
    try:
        for name,spec in DESCRIPTORS:field(name,spec)
        at=r.i;n=r.count(6);last=-1
        for _ in range(n):
            definition=r.u()
            if definition==NONE or definition<=last:raise ValueError('schema definition ordering')
            last=definition
            module=None
            if r.flag():
                nbytes=r.u();off=r.i;raw=r.take(nbytes);raw.decode('utf8')
                module=raw;ranges.append(('SchemaIdentity.module',off,nbytes,raw,definition))
            name=r.u();kind=r.select(3)
            if kind in (0,2):typ(r)
            if kind==2:
                size=r.u();off=r.i;raw=r.take(size);raw.decode('utf8')
                roles=defaults_roles(raw,off)
                for role,pos,length,value in roles:ranges.append((role,pos,length,value,definition))
                r.flag()
            schemas.append({'definition':definition,'name_symbol_word':name,'kind':kind})
        anchors['schema_identities']=[at,n,r.i]
        for name,spec in AFTER:field(name,spec)
        if expected_pool is not None and r.i!=expected_pool:raise ValueError('middle endpoint mismatch')
        return anchors,ranges,schemas,r.i
    except (ValueError,UnicodeError) as exc:
        raise ValueError(f'middle decode at {r.i}, last field {next(reversed(anchors),None)}: {exc}') from exc
# Read exact typed ExprError payload and BLOCK_LIST references. Never load changed bytes.
def error_payload(words,blocks,extra,n_tags,pool_size):
    if len(words)!=6 or words[0]!=1:raise ValueError('structured error shape')
    names=[string_index(x) for x in words[1:4]]
    if any(x is None or x>=pool_size for x in names):raise ValueError('error string id')
    def block(raw,width):
        idx=string_index(raw)
        if idx is None or idx>=len(blocks):raise ValueError('error list block')
        start,length,result,owner,flags,res=blocks[idx]
        if flags!=0 or res!=b'\0'*3 or start>len(extra) or length>len(extra)-start:raise ValueError('error list bounds')
        xs=extra[start:start+length]
        if not xs or len(xs)!=1+xs[0]*width:raise ValueError('error list extent')
        return xs[1:]
    fields=block(words[4],2);facets=block(words[5],1)
    for f,expr in zip(fields[::2],fields[1::2]):
        idx=string_index(f)
        if idx is None or idx>=pool_size or expr>=n_tags:raise ValueError('error field range')
    return names,len(fields)//2,len(facets)
def errors(body,source_count,pool_size):
    r=Reader(body)
    def span():
        sid=r.u();a=r.u(8);b=r.u(8)
        if sid>=source_count or b<a:raise ValueError('span')
    for _ in range(r.count(20)):span()
    for _ in range(r.count()):
        if r.flag():span()
    if r.u()>=source_count:raise ValueError('source')
    tags=[x[0] for x in r.vec('B')];r.skipvec(1);r.skipvec(1)
    data=r.vec('II');extra=[x[0] for x in r.vec('I')]
    r.skipvec(1);r.skipvec(8);r.skipvec(1);r.skipvec(8);r.skipvec(1);r.skipvec(8)
    blocks=r.vec('4IB3s')
    if len(tags)!=len(data):raise ValueError('tags/data')
    refs=collections.defaultdict(list)
    for instruction,(tag,(at,n)) in enumerate(zip(tags,data)):
        if tag!=106:continue
        if at>len(extra) or n>len(extra)-at:raise ValueError('error payload range')
        ids,nfields,nfacets=error_payload(extra[at:at+n],blocks,extra,len(tags),pool_size)
        for role,idx in zip(('ExprError.family','ExprError.family_identity','ExprError.variant'),ids):
            refs[idx].append({'role':role,'instruction_index':instruction,'fields':nfields,'facets':nfacets})
    return refs
def norm(raw,roots):
    for k,root in enumerate(roots):raw=raw.replace(root,b'<root'+str(k).encode()+b'>')
    return raw.decode('utf8','replace')
def classify_middle(b,roots,expected=None):
    sources,symbols,body=headers(b);start,prior_anchors,refs=prefix(body,len(sources))
    if expected:
        assert sha(b)==expected['image_sha'] and sha(body)==expected['payload_after_headers_sha'] and start==expected['prefix_end']
        pool=expected['pool_offset']
    else:
        priorp,_=classify(b,roots,'collision-nominal')
        pool=priorp['pool_offset']
    anchors,ranges,schemas,end=middle(body,start,pool)
    assert end==pool
    rows,items,blob_start,blob_end=parse_pool(body,pool,True)
    parse_pool(body,blob_end,False)
    if expected:
        assert len(items)==expected['pool_count'] and blob_start==expected['string_blob_start'] and blob_end==expected['string_blob_end']
    erefs=errors(body,len(sources),len(items))
    all_offsets=sorted(set(o for root in roots for o in offsets(body,root)))
    records=[];role_counts=collections.Counter()
    for root in roots:
        for o in offsets(body,root):
            matches=[(role,pos,n,raw,df) for role,pos,n,raw,df in ranges if pos<=o and o+len(root)<=pos+n]
            if len(matches)>1:raise ValueError('overlapping typed ranges')
            if matches:
                role,pos,n,raw,df=matches[0];role_counts[role]+=1
                records.append({'offset':o,'role':role,'definition_id':df,'typed_range_start':pos,'typed_range_len':n,'text':norm(raw,roots)})
                continue
            found=[(i,at,n) for i,(at,n) in enumerate(rows) if blob_start+at<=o and o+len(root)<=blob_start+at+n]
            if len(found)==1:
                idx,at,n=found[0];roles=dict(refs[idx]);new=erefs[idx]
                if new:role_counts['pool_with_error_role']+=1
                elif roles:role_counts['pool_with_prior_role']+=1
                else:role_counts['pool_untyped']+=1
                records.append({'offset':o,'role':'string_pool','index':idx,'text':norm(items[idx],roots),'prior_refs':roles,'error_refs':new})
            else:role_counts['outside_unclassified']+=1;records.append({'offset':o,'role':'outside_unclassified'})
    return {'image_sha':sha(b),'prefix_end':start,'middle_anchors':anchors,'pool_start':pool,'middle_end':end,'exact_middle_endpoint':end==pool,
            'schema_count':len(schemas),'schema_semantics_counts':dict(collections.Counter(x['kind'] for x in schemas)),
            'role_counts':dict(role_counts),'root_offset_count':len(all_offsets),'error_expression_count':sum(len(x) for x in erefs.values())//3,
            'records':sorted(records,key=lambda x:x['offset'])}
# Independent pure controls.
def refusal(fn):
    try:fn()
    except (ValueError,UnicodeError,AssertionError):return True
    raise AssertionError('unexpected model acceptance')
path=b'/tmp/example/Mode';literal=b'k1:x' + b't'+str(len(path)).encode()+b':'+path+b'v5:Ready0;'+b'k1:y'+b's'+str(len(path)).encode()+b':'+path
roles=defaults_roles(literal,0);assert [r[0] for r in roles if r[3]==path]==['canonical_defaults.nominal_family','canonical_defaults.string_literal']
utf=b'k1:x' + b's2:'+bytes.fromhex('c3a9');assert defaults_roles(utf,0)[-1][3]==bytes.fromhex('c3a9')
controls={'nominal_literal_distinct':True,'utf8_byte_length':True,
          'utf8_truncated':refusal(lambda:defaults_roles(utf[:-1],0)),
          'defaults_unknown_tag':refusal(lambda:defaults_roles(b'k1:xz',0)),
          'defaults_bad_collection_count':refusal(lambda:defaults_roles(b'k1:xl2;n',0)),
          'defaults_truncated_tag':refusal(lambda:defaults_roles(literal[:-1],0)),
          'malformed_option':refusal(lambda:d(Reader(b'\x02'),O(U))),
          'malformed_enum':refusal(lambda:d(Reader(b'\x03'),E(U,U))),
          'malformed_vector':refusal(lambda:d(Reader(b'\x02\0\0\0'),V(U))),
          'duplicate_map':refusal(lambda:d(Reader(struct.pack('<5I',2,1,2,1,3)),M(U,U))),
          'type_nested':True,'truncated_type':refusal(lambda:typ(Reader(bytes([16])))),
          'zero_id':refusal(lambda:string_index(0)),'none_distinct':string_index(NONE) is None,
          'one_based_first_last':string_index(1)==0 and string_index(2)==1,
          'error_bad_id':refusal(lambda:error_payload([1,1,3,1,1,1],[],[],0,2))}
typ(Reader(bytes([16,41,7])))
save('synthetic',controls)
reports={}
for case in ('xts','xld'):
    chosen={}
    for path in (OLD/'cache'/(case+'-xsh-receipts')).glob('*.whole.xshprep'):
        b=path.read_bytes();ks=[k for k,h in PIN[case].items() if h==sha(b)]
        assert len(ks)==1;chosen[ks[0]]=b
    assert set(chosen)=={'A','B'}
    reports[case]={}
    for k in ('A','B'):
        report=classify_middle(chosen[k],[str(OLD/'source'/case/k).encode()],prior[case][k])
        reports[case][k]=report;save('middle-census',reports)
        print(case,k,report['role_counts'],report['schema_count'],report['middle_end'],flush=True)
        # Typed section endpoint and truncated body in independent memory, no altered file.
        src,_,body=headers(chosen[k]);assert refusal(lambda:middle(body,report['prefix_end'],report['pool_start']+1))
        assert refusal(lambda:middle(body[:report['middle_anchors']['schema_identities'][0]+5],report['prefix_end'],report['pool_start']))
# Actual fresh nominal and error identity/literal fixture, never modified prior images.
cache=ROOT/'cache';cache.mkdir(mode=0o700);trees={k:ROOT/'trees'/k for k in ('A','B')}
lit=str(trees['A']/'helper.xsh')+'.Failure'
helper=('##! Schema fixture.\n## Error.\nexport error Failure = Bad(detail: Str)\n'
        '## Nominal package.\nexport nominal type Package = {id: Str}\n'
        '## Settings.\nexport type Settings = {literal: Str = '+json.dumps(lit)+', number: Int = 7}\n'
        '## Make settings.\nexport pure make() -> Settings { Settings() }\n'
        '## Make package.\nexport pure package() -> Package { Package(id: "ok") }\n')
entry=('use helper\nlet settings = helper.make()\nlet pkg = helper.package()\n'
       'let failure: helper.Failure = helper.Failure.Bad(detail: "failed")\n'
       'print $settings.literal\nprint $pkg.id\nprint failure.message\nprint '+json.dumps(lit)+'\n')
runs=[];fixtures={}
for k,t in trees.items():
    t.mkdir(parents=True);(t/'helper.xsh').write_text(helper);(t/'entry.xsh').write_text(entry)
    before=set(cache.glob('*.whole.xshprep'));ref=None
    for step,setting in [('off','off'),('enabled',str(cache)),('repeat',str(cache))]:
        env={key:v for key,v in os.environ.items() if not key.startswith('XSH_')};rec=ROOT/(k+'-'+step+'.receipt')
        env.update(XSH_PREPARED_CACHE=setting,XSH_PREPARED_CACHE_RECEIPT=str(rec),XSH_MODULE_PATH='.',TMPDIR=str(ROOT))
        z=subprocess.run([str(XSH),str(t/'entry.xsh')],cwd=t,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        row={'tree':k,'step':step,'status':z.returncode,'stdout_sha':sha(z.stdout),'stderr_sha':sha(z.stderr),'stdout':z.stdout.replace(str(ROOT).encode(),b'<scratch>').decode('utf8','replace'),'stderr':z.stderr.replace(str(ROOT).encode(),b'<scratch>').decode('utf8','replace'),'receipt':json.loads(rec.read_text()) if rec.exists() else None}
        runs.append(row);save('fixture-runs',runs)
        got=(z.returncode,z.stdout,z.stderr)
        if ref is None:
            assert z.returncode==0 and not z.stderr and z.stdout.startswith((lit+'\nok\n').encode()) and z.stdout.endswith((lit+'\n').encode()),row
            ref=got
        else:assert got==ref,row
    diff=set(cache.glob('*.whole.xshprep'))-before;assert len(diff)==1
    report=classify_middle(next(iter(diff)).read_bytes(),[str(trees['A']).encode(),str(trees['B']).encode()])
    fixtures[k]=report;save('fixture-census',fixtures)
    print('fixture',k,report['role_counts'],flush=True)
print('DONE',len(runs),flush=True)
