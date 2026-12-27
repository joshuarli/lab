# Actual direct/context witness: originals only, no alternate image decoder.
import collections,hashlib,json,struct,sys
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(path,h):
    b=Path(path).read_bytes()
    if sha(b)!=h:raise ValueError('pinned input')
    return b
p=pinned(sys.argv[7],'69123e47988fdba126d4b81c823c2e19e09dbfac11043b49c211295e69ff0378').decode()
exec(p[:p.index("report={'pinned_execution_sha'")])
prior=json.loads(pinned(sys.argv[8],'6423e4e5bac4a4a98c9a37a3785f703c2c870aaee5296645eb8a27b1a45f300b'))
old=Path(sys.argv[9]);middle_old=json.loads(pinned(sys.argv[10],'c24682dc11cbc978e0807e6b9a8569b8168aefbfe822219fa849d89bbe5f2724'))
contract=json.loads(pinned(sys.argv[11],'546990f1065801adf42154dff4e34ca9f9c5a5d022735d69d3e0fd2e7413c6ad'))
prior94=json.loads(pinned(sys.argv[12],'274b0b94f525e23fd493d1de6dae4742b0d5c374032d30f90c21bbd736dcd55e'))
NONE=2**32-1
def req(ok,m):
    if not ok:raise ValueError(m)
def one(w,n,opt=False):
    if opt and w==NONE:return None
    req(1<=w<=n and w!=NONE,'one-based domain');return w-1
def zero(w,n,opt=False):
    if opt and w==NONE:return None
    req(0<=w<n and w!=NONE,'zero-based domain');return w
def owner_range(dst,start,count,role):
    req(start<=len(dst) and count<=len(dst)-start,'owner range')
    for i in range(start,start+count):
        req(dst[i] is None,'owner overlap');dst[i]=role
def schema_child_tag(tag,w,n):
    req(0<=tag<10,'schema tag')
    if tag in (0,7):return ('String',one(w,n))
    if tag==9:
        req(w!=NONE,'union ordinal NONE');return ('UnionOrdinal',w)
    req(w==NONE,'absent schema child name');return ('None',None)
def map_sorted(xs):
    req(all(a<b for a,b in zip(xs,xs[1:])),'spelling order/duplicate')
def tests():
    def no(fn):
        try:fn()
        except ValueError:return True
        raise AssertionError('negative accepted')
    owner=[None,None];owner_range(owner,0,2,'record')
    return {'zero_string':no(lambda:one(0,2)),
        'out_of_range':no(lambda:one(3,2)), 'none_required':no(lambda:one(NONE,2)),
        'none_optional':one(NONE,2,True) is None,
        'zero_index_valid':zero(0,2)==0,
        'same_number_distinct_domains':schema_child_tag(9,1,2)==('UnionOrdinal',1) and schema_child_tag(0,1,2)==('String',0),
        'nonfield_none':schema_child_tag(1,NONE,2)==('None',None),
        'nonfield_string_refused':no(lambda:schema_child_tag(1,1,2)),
        'unknown_component_tag':no(lambda:schema_child_tag(10,1,2)),
        'owner_overlap':no(lambda:owner_range(owner,1,1,'family')),
        'owner_outside':no(lambda:owner_range(owner,2,1,'field')),
        'canonical_spelling_order':no(lambda:map_sorted([b'z',b'a'])),
        'duplicate_spelling':no(lambda:map_sorted([b'a',b'a'])),
        'truncated':no(lambda:ns48['Reader'](bytes(3)).u())}
def scan(blob,pool,root,previous):
    req(len(blob)<64*1024*1024,'image size')
    src,syms,body=ns48['headers'](blob);end,a,_=ns48['prefix'](body,len(src))
    ma,_,_,mp=ns48['middle'](body,end,pool);req(mp==pool,'middle endpoint')
    _,strings,_,be=ns48['parse_pool'](body,pool,True);_,_,_,bb=ns48['parse_pool'](body,be,False)
    s=ns64['Suffix'](body,bb,len(src),lambda *args:None);s.run();req(s.r.i==len(body),'exact body endpoint')
    anchors={**a,**ma,**s.a}
    req(previous['image_sha']==sha(blob) and previous['body_bytes']==len(body),'LAB94 original')
    for name,n,size in previous['raw_sections']:
        if name in anchors:req(anchors[name][1]==n and anchors[name][2]-anchors[name][0]==size,'LAB94 section '+name)
    def vector(name,fmt):return ns57['vectors'](body,anchors,name,fmt)
    def rows(name):
        r=ns48['Reader'](body);r.i=anchors[name][0];n=r.count();req(n==anchors[name][1],'row count '+name)
        return r,n
    def finish(r,name):req(r.i==anchors[name][2],'section endpoint '+name)
    def parse_spec(r,spec):return ns48['d'](r,spec)
    specs=dict(ns48['DESCRIPTORS']+ns48['AFTER'])
    def n(name):return anchors[name][1]
    physical={};roles=collections.Counter();ids=collections.Counter();none=collections.Counter();root_roles=collections.Counter();values={}
    src_names={name:i for i,(name,_) in enumerate(src) if name.startswith(root+'/')}
    def string(w,role,site,offset,optional=False,sem='fixed'):
        idx=one(w,len(strings),optional)
        req(0<=offset<=len(body)-4 and struct.unpack_from('<I',body,offset)[0]==w,'actual String word')
        key=canon([role,site]).decode();req(key not in values and offset not in physical,'unique direct field')
        if idx is None:
            value=('none',);none[role]+=1
        else:
            raw=strings[idx];text=raw.decode()
            if sem in ('nominal','module') and text.startswith(root+'/'):
                candidates=[]
                for label,slot in src_names.items():
                    if sem=='module' and text==label:candidates.append(('module',slot))
                    elif sem=='nominal' and text.startswith(label+'.'):
                        suffix=text[len(label)+1:]
                        if suffix and all(v.isidentifier() for v in suffix.split('.')):candidates.append(('nominal',slot,suffix))
                req(len(candidates)==1,'canonical source owner '+role)
                value=candidates[0];root_roles[role]+=1
            else:value=('fixed',sha(raw),len(raw))
            roles[role]+=1
        values[key]=value;physical[offset]=(role,w)
    def fixed_rows(name,fmt,entries):
        width=struct.calcsize('<'+fmt)
        for j,row in enumerate(vector(name,fmt)):
            for field,role,opt,sem in entries:
                string(row[field],role,[name,j],anchors[name][0]+4+j*width+field*4,opt,sem)
    fixed_rows('driver_programs','6I',[(5,'DriverProgram.owner',True,'module')])
    fixed_rows('binding_identities','3IB3s',[(0,'BindingIdentity.name',False,'fixed'),(2,'BindingIdentity.owner',True,'module')])
    fixed_rows('function_metadata','IBB2s',[(0,'FunctionMetadata.owner',True,'module')])
    fixed_rows('driver_sync','2IB3s',[(0,'DriverSync.name',False,'fixed')])
    for j,(w,ty,slot,binding,flags,res) in enumerate(vector('driver_slots','4IB3s')):
        req((w==NONE)==bool(flags&8),'temporary slot String presence')
        string(w,'DriverSlot.name',['driver_slots',j],anchors['driver_slots'][0]+4+j*20,bool(flags&8))
    r,nf=rows('functions')
    for j in range(nf):
        off=r.i;w=r.u();string(w,'FullFunction.name',['functions',j],off);r.select(2);r.u();r.take(36)
    finish(r,'functions')
    fixed_rows('params','IB3s',[(0,'FullParam.name',False,'fixed')])
    fixed_rows('captures','6I',[(0,'FullCapture.name',False,'fixed'),(4,'FullCapture.owner',True,'module')])
    fixed_rows('validations','II',[(1,'FullValidation.diagnostic_name',False,'fixed')])
    fixed_rows('links','III',[(0,'FullLink.namespace',False,'module'),(1,'FullLink.member',False,'fixed')])
    fixed_rows('call_row_fields','II',[(0,'FullRowEvidenceField.name',False,'fixed')])
    fixed_rows('scheme_row_lacks','I',[(0,'SchemeRowLacks.field_spelling',False,'fixed')])
    lacks=[strings[w-1] for (w,) in vector('scheme_row_lacks','I')]
    for _,_,start,count in vector('scheme_row_parameters','4I'):
        req(start<=len(lacks) and count<=len(lacks)-start,'row lacks range')
        map_sorted(lacks[start:start+count])
    for section,role in [('scheme_callable_parameters','FullSchemeCallableParameter.name'),('wrapper_fields','FullWrapperField.name')]:
        r,k=rows(section);spec=specs[section];req(spec[0]=='seq' and spec[1][0]=='U','first String field')
        for j in range(k):
            off=r.i;string(r.u(),role,[section,j],off)
            for field in spec[1][1:]:parse_spec(r,field)
        finish(r,section)
    r,k=rows('scheme_validations')
    for j in range(k):
        off=r.i;w=r.u();lo=int.from_bytes(r.take(8),'little',signed=True);hi=int.from_bytes(r.take(8),'little',signed=True);tag=r.select(4)
        req(r.take(7)==bytes(7),'validation reserved')
        req((tag==2)==(w!=NONE) and (lo<=hi if tag==3 else lo==hi==0),'validation tag contextual field')
        string(w,'FullSchemeValidation.nominal_name',['scheme_validations',j],off,tag!=2,'nominal')
    finish(r,'scheme_validations')
    # Distinguish actual FullSchemeField owner ranges before interpreting each word.
    field_owner=[None]*n('scheme_fields');field_groups=[]
    nodes=vector('scheme_types','4IB3s')
    node_tags=collections.Counter()
    for j,(first,second,start,count,tag,reserved) in enumerate(nodes):
        req(reserved==bytes(3) and 0<=tag<13,'scheme type tag')
        node_tags[tag]+=1
        if tag==0:one(first,n('type_tags'));req(second==0 and count==0,'ground payload');ids['SchemeTypeNode.Ground.TypeId']+=1
        elif tag==1:zero(first,n('scheme_callable_values'));req(second==0 and count==0,'relationship payload');ids['SchemeTypeNode.SchemeCallable.relationship']+=1
        elif tag==2:req(first!=NONE and second==0 and count==0,'binder payload');ids['SchemeTypeNode.Parameter.scoped_ordinal_hold']+=1
        elif tag==3:zero(first,n('scheme_callable_monotypes'));req(second==0 and count==0,'monotype payload');ids['SchemeTypeNode.Callable.monotype']+=1
        elif tag in (4,6,7,9):zero(first,len(nodes));req(second==0 and count==0,'unary payload');ids['SchemeTypeNode.unary.SchemeTypeId']+=1
        elif tag in (5,8):zero(first,len(nodes));zero(second,len(nodes));req(count==0,'binary payload');ids['SchemeTypeNode.binary.SchemeTypeId']+=2
        elif tag==10:
            req(second==0,'record payload');owner_range(field_owner,start,count,'record');field_groups.append((start,count,'record'))
            ids['SchemeTypeNode.Record.row_binder_or_NONE_hold']+=1
        elif tag==11:
            req(first==0 and second==0 and count>=2 and start<=n('scheme_children') and count<=n('scheme_children')-start,'union payload')
            ids['SchemeTypeNode.Union.child_range']+=1
        else:
            zero(first,len(nodes));zero(second,n('scheme_validations'));req(count==0,'validated payload');ids['SchemeTypeNode.Validated.type_and_validation']+=2
    r,k=rows('scheme_operations');variants=specs['scheme_operations'][1];operation_tags=collections.Counter()
    for j in range(k):
        tag=r.select(len(variants));operation_tags[tag]+=1
        spec=variants[tag];parts=spec[1] if spec[0]=='seq' else None;req(parts is not None,'operation row descriptor')
        row=[];offsets=[]
        for part in parts:offsets.append(r.i);row.append(parse_spec(r,part))
        if tag==0:
            string(row[2],'FullSealedOperation.variant',['scheme_operations',j],offsets[2])
            start,count=row[3];owner_range(field_owner,start,count,'family');field_groups.append((start,count,'family'))
        elif tag==2:string(row[1],'FullSealedOperation.field',['scheme_operations',j],offsets[1])
        elif tag==4:string(row[4],'FullSealedOperation.constant_key',['scheme_operations',j],offsets[4],True)
        elif tag==8:
            start,count=row[2];owner_range(field_owner,start,count,'override');field_groups.append((start,count,'override'))
    finish(r,'scheme_operations')
    req(all(x is not None for x in field_owner),'unowned scheme field role')
    fs=vector('scheme_fields','II')
    for j,(w,ty) in enumerate(fs):
        owner=field_owner[j];zero(ty,len(nodes))
        string(w,'FullSchemeField.'+owner,['scheme_fields',j],anchors['scheme_fields'][0]+4+j*8,False,'nominal' if owner=='family' else 'fixed')
    for start,count,owner in field_groups:
        keys=[strings[w-1] for w,_ in fs[start:start+count]]
        if owner=='record':map_sorted(keys)
        else:req(len(set(keys))==len(keys),'duplicate scheme field names')
    r,k=rows('scheme_application_arguments')
    for j in range(k):
        r.u();tag=r.select(3)
        if tag==1:
            off=r.i;string(r.u(),'FullApplicationArgumentKind.named',['scheme_application_arguments',j],off)
    finish(r,'scheme_application_arguments')
    for j,(tag,res,w,expect) in enumerate(vector('scheme_schema_children','B3sII')):
        req(res==bytes(3),'schema child reserved');zero(expect,n('scheme_schema_expectations'))
        role,value=schema_child_tag(tag,w,len(strings))
        if role=='String':
            string(w,'FullSchemeSchemaChild.'+('field' if tag==0 else 'callable_parameter'),['scheme_schema_children',j],anchors['scheme_schema_children'][0]+4+j*12+4)
        elif role=='UnionOrdinal':ids['FullSchemeSchemaChild.union_ordinal_owner_hold']+=1
        else:none['FullSchemeSchemaChild.absent_name']+=1
    # Conditional materialization edges must be selected by actual parent kind.
    edge_owner=[None]*n('materialization_edges')
    mnodes=vector('materialization_nodes','B3sIII')
    for j,(kind,res,start,count,leaf) in enumerate(mnodes):
        req(res==bytes(3) and kind<8,'materialization kind');owner_range(edge_owner,start,count,kind)
        if kind==1:zero(leaf,n('materialization_leaves'))
        else:req(leaf==NONE,'materialization inactive leaf')
    req(all(x is not None for x in edge_owner),'unowned materialization edge')
    for j,(w,node) in enumerate(vector('materialization_edges','II')):
        zero(node,len(mnodes));kind=edge_owner[j]
        req((w!=NONE)==(kind in (2,7)),'materialization edge contextual name')
        string(w,'FullMaterializationEdge.name',['materialization_edges',j],anchors['materialization_edges'][0]+4+j*8,kind not in (2,7))
    # Independent simple direct ID domains; deeper owner relations remain held.
    root_word=struct.unpack_from('<I',body,a['binding_identities'][2])[0];one(root_word,n('driver_programs'),True);ids['driver_root']+=1
    for start,length,result,owner,flags,reserved in vector('blocks','4IB3s'):
        req(result==NONE and reserved==bytes(3),'block result/reserved');ids['FullBlock.result_NONE']+=1
        if owner!=NONE:
            if owner&(1<<31):one(owner&~(1<<31),n('driver_steps'));ids['FullBlock.driver_owner']+=1
            else:one(owner,n('functions'));ids['FullBlock.function_owner']+=1
    starts=[w for w, in vector('function_instruction_starts','I')]
    req(len(starts)==n('functions') and starts==sorted(starts) and all(w<=n('tags') for w in starts),'function instruction starts')
    ids['function_instruction_starts']+=len(starts)
    cold=vector('param_cold','III');prev=-1
    for param,default,validation in cold:
        zero(param,n('params'));req(param>prev,'cold params duplicate/order');prev=param
        zero(default,n('values'),True);zero(validation,n('validations'),True);ids['FullParamCold.indexes']+=3
    for w, in vector('slot_type_facts','I'):one(w,n('type_tags'),True);ids['slot_type_facts']+=1
    return {'image_sha':sha(blob),'string_role_counts':dict(roles),'absent_role_counts':dict(none),'root_owner_role_counts':dict(root_roles),
       'typed_string_sites':len(physical),'selected_dependent_id_checks':dict(ids),'scheme_node_tag_counts':dict(node_tags),
       'scheme_operation_tag_counts':dict(operation_tags),'semantic_value_sha':sha(canon(values))},values
def inputs():
    for c,label in [('fixture','original'),('lookup','initial-negative'),('xts','scanner')]:
        for arm in 'AB':
            a=next(x for x in exe['artifacts'] if (x['case'],x['arm'],x['label'])==(c,arm,label))
            was=next(x for x in prior['arms'] if (x['case'],x['arm'],x['label'])==(c,arm,label))
            b=inspect_blob(a,'images');req(sha(b)==was['image_sha'],'LAB73 exact image')
            yield 'lab73-'+c,arm,b,was['pool_start'],str(ROOT/c/NAMES[arm])
    for c in ('xts','xld'):
        for arm in 'AB':
            was=middle_old[c][arm]
            matches=[p for p in (old/'cache'/(c+'-xsh-receipts')).glob('*.whole.xshprep') if sha(p.read_bytes())==was['image_sha']]
            req(len(matches)==1,'LAB28 exact image')
            yield 'lab65-'+c,arm,matches[0].read_bytes(),was['pool_start'],str(old/'source'/c/arm)
def main():
    out=Path(sys.argv[6]);ctrl=tests();req(all(ctrl.values()),'controls')
    report={'synthetic':ctrl,'pairs':{},'activation':False};earlier={}
    for case,arm,blob,pool,root in inputs():
        r,values=scan(blob,pool,root,prior94['pairs'][case][arm])
        pair=report['pairs'].setdefault(case,{})
        pair[arm]=r
        if arm=='A':earlier[case]=(r,values)
        else:
            before,vals=earlier.pop(case)
            req(set(vals)==set(values),'matched selected role sites')
            mismatch=[key for key in vals if vals[key]!=values[key]]
            pair['semantic_role_mismatches']=mismatch
            pair['selected_semantic_equal']=not mismatch
            pair['id_check_count_equal']=before['selected_dependent_id_checks']==r['selected_dependent_id_checks']
        out.write_text(json.dumps(report,indent=2)+'\n')
        print(case,arm,{'string_sites':r['typed_string_sites'],'semantic_equal':pair.get('selected_semantic_equal'),'root_roles':r['root_owner_role_counts'],'selected_id_checks':sum(r['selected_dependent_id_checks'].values())},flush=True)
if __name__=='__main__':main()
