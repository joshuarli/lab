# Offline selected codec audit. No executable or altered image output.
import base64,bisect,collections,hashlib,json,struct,sys,time,zlib
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':')).encode()
def frozen_bytes(p,h):
    b=Path(p).read_bytes()
    if sha(b)!=h:raise ValueError('frozen artifact')
    return b
p=frozen_bytes(sys.argv[7],'69123e47988fdba126d4b81c823c2e19e09dbfac11043b49c211295e69ff0378').decode()
exec(p[:p.index("report={'pinned_execution_sha'")])
prior=json.loads(frozen_bytes(sys.argv[8],'6423e4e5bac4a4a98c9a37a3785f703c2c870aaee5296645eb8a27b1a45f300b'))
res=json.loads(frozen_bytes(sys.argv[9],'72c0a0b134f1b858c68e57207512038f97554a6699c7d8607a3ccd74726d54bd'))
region=json.loads(frozen_bytes(sys.argv[10],'caf6913bfbc94ea475227a3b6ca0307e62d23aaff5cc9306dcc559a1afb2eb00'))
old=Path(sys.argv[11]);mid_old=json.loads(frozen_bytes(sys.argv[12],'c24682dc11cbc978e0807e6b9a8569b8168aefbfe822219fa849d89bbe5f2724'))
caps=Path(sys.argv[13]);cap_receipt=json.loads(frozen_bytes(caps/'result.json','a194250eaef72e3b07def3f01039afcd87c817197d63ae42fc0e9451d62be020'))
NONE=2**32-1
def req(ok,label):
    if not ok:raise ValueError(label)
def idx(w,n,optional=False):
    if optional and w==NONE:return None
    req(1<=w<=n and w!=NONE,'one-based typed reference bounds')
    return w-1
class Packed:
    def __init__(self,extra,blocks,nexpr,nloc,nsym,emit):
        self.extra=extra;self.blocks=blocks;self.nexpr=nexpr;self.nloc=nloc;self.nsym=nsym;self.emit=emit
        self.budget=4*len(extra)+64
    def words(self,start,count):
        req(start<=len(self.extra) and count<=len(self.extra)-start,'payload range')
        self.budget-=count;req(self.budget>=0,'payload budget')
        return self.extra[start:start+count]
    def block(self,w,width):
        start,count,result,owner,flags,reserved=self.blocks[idx(w,len(self.blocks))]
        req(flags==0 and result==NONE and reserved==bytes(3),'list block kind/result/reserved')
        xs=self.words(start,count)
        req(bool(xs) and xs[0]*width+1==len(xs),'list frame endpoint')
        return start+1,xs[1:]
    def expr(self,w):req(0<=w<self.nexpr,'expr bound')
    def row(self,row,tag,start,count):
        xs=self.words(start,count)
        if tag==60:
            req(count==4,'method frame endpoint')
            self.expr(xs[0]);self.emit(xs[1],start+1,'ExprMethod.name',[row],False)
            _,args=self.block(xs[2],1)
            for w in args:self.expr(w)
            idx(xs[3],self.nloc)
        elif tag==106:
            req(count==6 and xs[0]==1,'structured error choice/frame endpoint')
            for j,role in enumerate(('ExprError.family','ExprError.family_identity','ExprError.variant'),1):
                self.emit(xs[j],start+j,role,[row],False)
            at,fields=self.block(xs[4],2)
            for j in range(0,len(fields),2):
                self.emit(fields[j],at+j,'ExprError.field_name',[row,j//2],False);self.expr(fields[j+1])
            _,facets=self.block(xs[5],1)
            for w in facets:ns57['symbol'](w,self.nsym)
        else:raise ValueError('unsupported selected tag')
def synthetic():
    seen=[]
    def e(w,p,role,site,optional):
        idx(w,4,optional);seen.append((p,role))
    p=Packed([1,1,1,1,1,1],[(4,2,NONE,NONE,0,bytes(3))],5,2,0,e)
    p.row(0,60,0,4);req(seen==[(1,'ExprMethod.name')],'numeric collision')
    def reject(f):
        try:f()
        except ValueError:return True
        raise AssertionError('unexpected acceptance')
    def new(xs,blocks=None):
        return Packed(xs,blocks or [(4,2,NONE,NONE,0,bytes(3))],5,2,0,e)
    t={'numeric_collision_not_string':True,
       'one_based_first_last':idx(1,4)==0 and idx(4,4)==3,
       'none_optional_only':idx(NONE,4,True) is None and reject(lambda:idx(NONE,4)),
       'zero':reject(lambda:idx(0,4)),'beyond':reject(lambda:idx(5,4)),
       'truncation':reject(lambda:new([1,1,1]).row(0,60,0,4)),
       'method_count':reject(lambda:new([1,1,1,1,1,1]).row(0,60,0,3)),
       'unknown_tag':reject(lambda:new([1,1,1,1]).row(0,61,0,4)),
       'error_choice':reject(lambda:new([0,1,1,1,1,1]).row(0,106,0,6)),
       'invalid_block_kind':reject(lambda:new([1,1,1,1,1,1],[(4,2,NONE,NONE,1,bytes(3))]).row(0,60,0,4)),
       'invalid_block_extent':reject(lambda:new([1,1,1,1,2,1]).row(0,60,0,4)),
       'numeric_expr_outside':reject(lambda:new([9,1,1,1,1,1]).row(0,60,0,4))}
    req(all(t.values()),'synthetic controls');return t
def scan(blob,pool,root):
    req(len(blob)<64*1024*1024,'input bound')
    src,syms,body=ns48['headers'](blob)
    end,a,_=ns48['prefix'](body,len(src))
    ma,_,_,actual_pool=ns48['middle'](body,end,pool);req(actual_pool==pool,'pool boundary')
    _,strings,_,be=ns48['parse_pool'](body,pool,True)
    _,_,_,bb=ns48['parse_pool'](body,be,False)
    suffix=ns64['Suffix'](body,bb,len(src),lambda *args:None);suffix.run()
    req(suffix.r.i==len(body),'body final endpoint')
    vector=ns57['vectors'];tags=vector(body,a,'tags','B');data=vector(body,a,'data','II')
    extra=[w[0] for w in vector(body,a,'extra','I')];base=a['extra'][0]+4
    blocks=vector(body,a,'blocks','4IB3s')
    identity_rows=vector(body,a,'binding_identities','3IB3s')
    names=ns65['source_slots'](src,root)[1]
    locations=suffix.a['locations'][1]
    refs={};physical={};counts=collections.Counter();selected=collections.Counter()
    def emit(w,offset,role,site,optional):
        req(0<=offset<=len(body)-4 and struct.unpack_from('<I',body,offset)[0]==w,'exact typed word')
        key=canon([role,site]).decode();req(key not in refs,'duplicate logical role')
        i=idx(w,len(strings),optional)
        if i is None:identity=['none'];content=None
        else:
            value=strings[i];content={'sha':sha(value),'bytes':len(value)}
            value_text=value.decode()
            if role in ('ExprError.family_identity','BindingIdentity.owner') and value_text.startswith(root+'/'):
                identity=ns65['identity'](value_text,role,names)
            else:identity=['fixed',content['sha'],content['bytes']]
        row={'role':role,'site':site,'offset':offset,'raw':w,'value':content,'identity':identity}
        refs[key]=row
        old=physical.get(offset)
        if old is not None:req(old['raw']==w and old['identity']==identity,'ambiguous physical role identity')
        else:physical[offset]=row
        counts[role]+=1
    walk=Packed(extra,blocks,len(tags),locations,len(syms),lambda w,pos,role,site,opt:emit(w,base+4*pos,role,['tags',*site],opt))
    req(len(tags)==len(data),'data cardinality')
    for j,((tag,),(start,count)) in enumerate(zip(tags,data)):
        if tag in (60,106):walk.row(j,tag,start,count);selected['tags:'+str(tag)]+=1
    for j,(name,ty,slot,binding,flags,reserved) in enumerate(vector(body,a,'driver_slots','4IB3s')):
        temporary=bool(flags&8);definition=bool(flags&16)
        req(flags&~31==0 and reserved==bytes(3),'driver slot flags')
        if temporary:req(name==NONE and binding==NONE and flags&1 and not(flags&22),'temporary slot')
        else:
            req(name!=NONE and (definition or flags&1) and not(definition and flags&3),'named slot flags')
            req(binding<len(identity_rows) and identity_rows[binding][0]==name,'lexical binding identity slot name')
        emit(name,a['driver_slots'][0]+4+j*20,'DriverSlot.name',['driver_slots',j],temporary)
        selected['driver_slots']+=1
    for j,(name,ty,flags,reserved) in enumerate(vector(body,a,'driver_sync','2IB3s')):
        req(flags&~3==0 and flags!=0 and reserved==bytes(3),'sync flags')
        emit(name,a['driver_sync'][0]+4+j*12,'DriverSync.name',['driver_sync',j],False)
        selected['driver_sync']+=1
    for j,(name,loc,owner,flags,reserved) in enumerate(identity_rows):
        req(flags&~3==0 and reserved==bytes(3),'binding identity flags')
        idx(loc,locations);ni=idx(name,len(strings));req(bool(strings[ni]),'empty binding name')
        oi=idx(owner,len(strings),True)
        if oi is not None:req(bool(strings[oi]),'empty owner')
        if flags&1:req(flags==1 and strings[ni]==b'args' and owner==NONE,'built-in binding')
        at=a['binding_identities'][0]+4+j*16
        emit(name,at,'BindingIdentity.name',['binding_identities',j],False)
        emit(owner,at+8,'BindingIdentity.owner',['binding_identities',j],True)
        selected['binding_identities']+=1
    return body,refs,physical,dict(counts),dict(selected),{'prefix_end':end,'pool_start':pool,'strings':len(strings),'body_end':len(body)}
def residual(case,arm,blob,body,physical):
    receipt=cap_receipt['cases'][case]['capsule_'+arm]
    cap=json.loads(zlib.decompress(frozen_bytes(caps/(case+'-'+arm+'.capsule.zlib'),receipt['compressed_sha'])))
    req(cap['original_sha']==sha(blob) and cap['activation'] is False and cap['original_size']==len(blob),'capsule identity')
    bodyoff=len(blob)-32-len(body);bodyend=len(blob)-32
    headers=[s for s in cap['segments'] if s['kind']=='header']
    req(len(headers)==1 and headers[0]['offset']+headers[0]['length']==bodyoff,'header/body boundary')
    sites=sorted(physical);seen=set();removed={};parts=[];orig=[];cursor=0
    for seg in cap['segments']:
        start=seg['offset'];n=seg['length'];end=start+n
        req(start==cursor and n>0,'capsule partition');cursor=end
        lo=max(start,bodyoff);hi=min(end,bodyend)
        if hi<=lo:continue
        l=lo-bodyoff;h=hi-bodyoff
        first=bisect.bisect_left(sites,l);last=bisect.bisect_left(sites,h)
        chosen=sites[first:last]
        if seg['kind']!='opaque':
            for at in chosen:
                req(seg['kind']=='u32' and at==l and h-l==4 and seg['data']['value']==physical[at]['raw'],'prior typed overlap')
                seen.add(at)
            continue
        raw=base64.b64decode(seg['data']['bytes'],validate=True)
        req(raw==blob[start:end],'prior bytes differ')
        orig.append(body[l:h]);at=l
        for pos in chosen:
            req(at<=pos and pos+4<=h,'typed crossing/overlap')
            parts.append(body[at:pos]);at=pos+4
            seen.add(pos);removed[pos]=physical[pos]
        parts.append(body[at:h])
    req(cursor==len(blob) and seen==set(sites),'all selected fields accounted')
    oldraw=b''.join(orig);newraw=b''.join(parts)
    req(sha(oldraw)==res[case][arm+'_body_opaque_sha'] and len(oldraw)==res[case][arm+'_body_opaque_bytes'],'prior residual identity')
    req(len(newraw)==len(oldraw)-4*len(removed),'residual byte accounting')
    return newraw,removed
def inputs():
    for case,label in [('fixture','original'),('lookup','initial-negative'),('xts','scanner')]:
        for arm in 'AB':
            a=next(x for x in exe['artifacts'] if (x['case'],x['arm'],x['label'])==(case,arm,label))
            was=next(x for x in prior['arms'] if (x['case'],x['arm'],x['label'])==(case,arm,label))
            blob=inspect_blob(a,'images')
            req(sha(blob)==was['image_sha'],'old LAB73 image')
            yield 'lab73-'+case,arm,blob,was['pool_start'],str(ROOT/case/NAMES[arm])
    for case in ('xts','xld'):
        for arm in 'AB':
            was=mid_old[case][arm]
            matches=[p for p in (old/'cache'/(case+'-xsh-receipts')).glob('*.whole.xshprep') if sha(p.read_bytes())==was['image_sha']]
            req(len(matches)==1,'old LAB28 image')
            yield 'lab65-'+case,arm,matches[0].read_bytes(),was['pool_start'],str(old/'source'/case/arm)
def main():
    output=Path(sys.argv[6]);ret={'synthetic':synthetic(),'pairs':{}}
    prev={}
    for c,k,blob,pool,root in inputs():
        body,refs,physical,counts,selected,bounds=scan(blob,pool,root)
        new,removed=residual(c,k,blob,body,physical)
        evidence={'image_sha':sha(blob),'body_sha':sha(body),'bounds':bounds,'counts':counts,'selected_rows':selected,
            'physical_selected':len(physical),'newly_typed_words':len(removed),'new_residual_bytes':len(new),'new_residual_sha':sha(new),
            'semantic_selected_sha':sha(canon({key:v['identity'] for key,v in refs.items()}))}
        if c=='lab73-fixture':
            old_offsets={r['at'] for r in region[k]['owners']}
            req(old_offsets<=set(removed),'ten differences not newly typed')
            evidence['ten_sites']=[removed[at] for at in sorted(old_offsets)]
        ret['pairs'].setdefault(c,{})[k]=evidence
        if k=='A':prev[c]=(refs,new,removed)
        else:
            prior_refs,prior_new,prior_removed=prev.pop(c)
            req(set(refs)==set(prior_refs),'selected row identity set')
            mismatch=[key for key,v in refs.items() if v['identity']!=prior_refs[key]['identity']]
            changes=[key for key,v in refs.items() if v['raw']!=prior_refs[key]['raw']]
            pair=ret['pairs'][c]
            pair['role_identity_mismatches']=mismatch;pair['raw_ordinal_changes']=len(changes)
            newchanges=[key for key in changes if refs[key]['offset'] in removed]
            req(all((refs[key]['offset'] in removed)==(prior_refs[key]['offset'] in prior_removed) for key in refs),'old/new typed partition changed')
            pair['newly_typed_raw_ordinal_changes']=len(newchanges)
            pair['new_residual_equal']=new==prior_new
            pair['new_residual_common_differences']=sum(a!=b for a,b in zip(new,prior_new))
            pair['new_residual_unpaired_bytes']=abs(len(new)-len(prior_new))
            if c=='lab73-fixture':
                req(len(newchanges)==10 and not mismatch and new==prior_new,'fixture complete semantic/residual closure')
                req({refs[key]['offset'] for key in newchanges}=={r['at'] for r in region[k]['owners']},'fixture changes exact ten')
            print(c,{'counts':counts,'raw_ordinal_changes':len(changes),'role_identity_mismatches':len(mismatch),'new_residual_equal':new==prior_new},flush=True)
        output.write_text(json.dumps(ret,indent=2)+'\n')
    req(not prev,'all pairs')
if __name__=='__main__':main()
