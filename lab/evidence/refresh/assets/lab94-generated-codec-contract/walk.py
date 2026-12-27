# Source-generated packed shape audit; no image encoding or execution.
import bisect,collections,hashlib,json,struct,sys
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def read_pin(path,h):
    b=Path(path).read_bytes()
    if sha(b)!=h:raise ValueError('pinned input')
    return b
p=read_pin(sys.argv[7],'69123e47988fdba126d4b81c823c2e19e09dbfac11043b49c211295e69ff0378').decode()
exec(p[:p.index("report={'pinned_execution_sha'")])
schema=json.loads(read_pin(sys.argv[8],'084d6a110cc53c06c99bb464aa6940a4ec8c24bf1bc112625b0d1918599bf46a'))
prior=json.loads(read_pin(sys.argv[9],'6423e4e5bac4a4a98c9a37a3785f703c2c870aaee5296645eb8a27b1a45f300b'))
old=Path(sys.argv[10]);mid_old=json.loads(read_pin(sys.argv[11],'c24682dc11cbc978e0807e6b9a8569b8168aefbfe822219fa849d89bbe5f2724'))
prior86=json.loads(read_pin(sys.argv[12],'438abb78aea9b544366b6d9c4c726db12bdcbe371fa57e094a7911986fcb06d2'))
NONE=2**32-1
def req(ok,m):
    if not ok:raise ValueError(m)
def word(role):return {'kind':'word','role':role}
def tup(*args):return {'kind':'tuple','items':list(args)}
def named(n):return {'kind':'named','name':n}
def optional(n):return {'kind':'Option','items':[n]}
def block(n,statements=False):return {'kind':'Vec','block_kind':'BLOCK_STATEMENTS' if statements else 'BLOCK_LIST','items':[n]}
def choice(*args):return {'kind':'choice','variants':{i:a for i,a in enumerate(args)}}
def repeat(n):return {'kind':'repeat','items':[n]}
EMPTY=tup()
# Exact source-indexed refinements and aliases, not inferred from payload values.
CUSTOM={
 'QualifiedName':tup(word('Symbol'),word('Symbol')),
 'FunctionName':choice(word('Symbol'),tup(word('Symbol'),word('Symbol'))),
 'FormatSpec':tup(choice(EMPTY,EMPTY,EMPTY),word('Raw')),
 'LoweredModuleExport':tup(word('Symbol'),{'kind':'choice','variants':{0:word('BindingIdentity'),3:tup(choice(EMPTY,EMPTY,EMPTY),word('Symbol')),4:tup(choice(EMPTY,EMPTY,EMPTY),word('Symbol'))}}),
 'crate::runtime::eval::IndexOperand<BuildExprId>':choice(word('Expr'),word('EndDistance')),
 'LoweredValueCheck':choice(named('LoweredTypeCheck'),word('Materialization'),word('SchemaExpectation'),word('Raw'),word('Raw'),EMPTY),
 'LoweredRecordUpdates':block(tup(block(word('Symbol')),word('Expr'),word('Location'))),
 'LoweredAssignPath':block(named('LoweredAssignStep')),
 'LoweredCompQualifiers':block(named('LoweredCompQualifier')),
 'BuildPatternIdSlots':repeat(optional(word('Slot'))),
 'super::super::super::LoweredCompFields':repeat(tup(word('Symbol'),named('LoweredCompTarget'),word('Location'))),
 'LoweredCompFields':repeat(tup(word('Symbol'),named('LoweredCompTarget'),word('Location'))),
}
CLOSED={'bool':2,'LoweredStrPredicate':2,'ReduceByOp':3,'HashAlgorithm':4,'crate::syntax::arena::UnknownFields':3,'crate::syntax::arena::ContextScopeKind':3,'crate::syntax::arena::RetrySchedule':2,'CallableKind':3}
class Held(Exception):pass
class Scan:
    def __init__(self,extra,blocks,domains,strings,syms):
        self.extra=extra;self.blocks=blocks;self.domains=domains;self.strings=strings;self.syms=syms
        self.budget=4*len(extra)+64;self.local={};self.held_constraints=collections.Counter()
    def charge(self,n):
        self.budget-=n;req(self.budget>=0,'word budget')
    def read(self,p,end,role):
        req(0<=p<end<=len(self.extra),'word extent')
        w=self.extra[p];old=self.local.get(p)
        req(old is None or old==role,'physical word role conflict')
        self.local[p]=role
        if role=='Symbol':ns57['symbol'](w,len(self.syms))
        elif role in ('String','Bytes','Location'):
            req(1<=w<=self.domains[role] and w!=NONE,'one-based '+role+' bounds')
        elif role in ('Expr','Stmt','Int','Bool','Pattern','Stage','Value'):
            req(w<self.domains[role],'zero-based '+role+' bounds')
        elif role not in ('Raw','Slot','ChoiceTag','Count','BlockId'):
            self.held_constraints[role]+=1  # actual type-domain semantic validator still required
        return w,p+1
    def region(self,start,n):
        req(start<=len(self.extra) and n<=len(self.extra)-start,'frame extent');self.charge(n);return start,start+n
    def open_block(self,w,flag):
        req(1<=w<=len(self.blocks),'block id')
        start,n,result,owner,flags,reserved=self.blocks[w-1]
        req(flags&1==flag and reserved==bytes(3) and result==NONE,'block kind/result/reserved')
        return self.region(start,n)
    def many(self,nodes,p,end,depth,mapkind=None):
        n,p=self.read(p,end,'Count');req(n<=end-p,'repeat bound')
        self.charge(n)
        prev=None;seen=set()
        for _ in range(n):
            start=p
            p=self.walk(nodes[0],p,end,depth+1)
            if mapkind:
                # Only exact String spelling order proven here; MapKey values
                # need dependent value-domain canonical comparison.
                if nodes[0]==word('String'):
                    key=self.strings[self.extra[start]-1]
                    req(prev is None or prev<key,'map key duplicate/order')
                    prev=key
                else:self.held_constraints['MapKey semantic order']+=1
                p=self.walk(nodes[1],p,end,depth+1)
        return p
    def walk(self,s,p,end,depth=0):
        req(depth<=100,'shape recursion')
        k=s['kind']
        if k=='word':return self.read(p,end,s['role'])[1]
        if k=='fixed_words':
            for _ in range(s['width']):_,p=self.read(p,end,s['role'])
            return p
        if k=='tuple':
            for node in s['items']:p=self.walk(node,p,end,depth+1)
            return p
        if k=='closed_tag':
            w,p=self.read(p,end,'ChoiceTag')
            if s['source_type'] not in CLOSED:raise Held(s['source_type'])
            req(w<CLOSED[s['source_type']],'closed tag')
            return p
        if k=='Option':
            w,p=self.read(p,end,'ChoiceTag');req(w in (0,1),'option tag')
            return self.walk(s['items'][0],p,end,depth+1) if w else p
        if k in ('Box','Arc'):
            items=s['items']
            if k=='Arc' and items==[{'kind':'unresolved','type':'super::super::super::require::PreparedSchema'}]:
                return self.walk(word('Schema'),p,end,depth+1)
            if k=='Arc':raise Held('unclassified Arc encoding')
            return self.walk(items[0],p,end,depth+1)
        if k=='Vec':
            if 'unresolved' in s:raise Held(s['unresolved'])
            w,p=self.read(p,end,'BlockId')
            a,b=self.open_block(w,int(s['block_kind']=='BLOCK_STATEMENTS'))
            q=self.many(s['items'],a,b,depth+1);req(q==b,'list block endpoint')
            return p
        if k in ('BTreeMap','FxHashMap'):
            return self.many(s['items'],p,end,depth+1,k)
        if k=='repeat':return self.many(s['items'],p,end,depth+1)
        if k=='named':
            v=schema['packed_nested'][s['name']]
            if v['kind']=='struct':rows=v['fields']
            else:
                t,p=self.read(p,end,'ChoiceTag')
                candidates=[r for r in v['variants'] if r['ordinal']==t]
                req(len(candidates)==1,'unknown nested variant')
                rows=candidates[0]['fields']
            return self.walk(tup(*(f['shape'] for f in rows)),p,end,depth+1)
        if k=='choice':
            w,p=self.read(p,end,'ChoiceTag');req(w in s['variants'],'choice tag')
            return self.walk(s['variants'][w],p,end,depth+1)
        if k=='custom':
            if s['name'] not in CUSTOM:raise Held(s['name'])
            return self.walk(CUSTOM[s['name']],p,end,depth+1)
        if k=='unresolved' and s['type']=='DeferKind':return self.walk(word('DeferKind'),p,end,depth+1)
        raise Held(s.get('type',k))
    def row(self,kind,row,start,n):
        a,b=self.region(start,n);self.local={};self.held_constraints.clear()
        if kind=='pattern' and row['name']=='Text':
            w,p=self.read(a,b,'BlockId');l,h=self.open_block(w,0)
            count,l=self.read(l,h,'Count');req(count==h-l,'text holes frame')
            for _ in range(count):_,l=self.read(l,h,'Pattern')
            for _ in range(count):_,p=self.read(p,b,'TextHole')
            for _ in range(count+1):_,p=self.read(p,b,'String')
        elif kind=='value' and row.get('custom'):
            if row['name']!='Set':raise Held('unknown custom value')
            p=self.walk(repeat(word('Value')),a,b)
        else:p=self.walk(tup(*(f['shape'] for f in row['fields'])),a,b)
        req(p==b,'exact row endpoint')
        return dict(self.local),dict(self.held_constraints)
def controls():
    def refuse(f):
        try:f()
        except ValueError:return True
        raise AssertionError('accepted negative control')
    def trial(xs,shape,blocks=None,strings=(b'a',b'b')):
        v=Scan(xs,blocks or [],{'String':len(strings),'Bytes':1,'Location':1,'Expr':3},strings,[])
        end=v.walk(shape,0,len(xs))
        req(end==len(xs),'trailing')
        return v.local
    def dictionary(items):
        req(items==sorted(set(items)),'canonical dictionary duplicate/order')
    tests={'numeric_collision':trial([1,1],tup(word('Raw'),word('String')))=={0:'Raw',1:'String'},
       'malformed_option':refuse(lambda:trial([2],optional(word('String')))),
       'unknown_choice':refuse(lambda:trial([2],choice(EMPTY,EMPTY))),
       'truncated':refuse(lambda:trial([1],tup(word('Raw'),word('String')))),
       'bad_one_based':refuse(lambda:trial([0],word('String'))),
       'wrong_block_kind':refuse(lambda:trial([1,0],block(word('String')),[(1,1,NONE,NONE,1,bytes(3))])),
       'block_out_of_bounds':refuse(lambda:trial([1],block(word('String')),[(2,1,NONE,NONE,0,bytes(3))])),
       'map_order':refuse(lambda:trial([2,2,0,1,0],{'kind':'FxHashMap','items':[word('String'),word('Raw')]})),
       'map_duplicate':refuse(lambda:trial([2,1,0,1,0],{'kind':'FxHashMap','items':[word('String'),word('Raw')]})),
       'canonical_duplicate':refuse(lambda:dictionary(['a','a'])),
       'canonical_order':refuse(lambda:dictionary(['b','a'])),
       'physical_role_conflict':refuse(lambda:trial([1,1,1,1,1],tup(block(word('String')),block(word('Raw')),word('Raw'),word('Raw'),word('Raw')),[(3,2,NONE,NONE,0,bytes(3))]))}
    try:trial([1],{'kind':'unresolved','type':'Unknown'})
    except Held:tests['unknown_type_held']=True
    else:raise AssertionError('unknown type accepted')
    req(all(tests.values()),'negative controls');return tests
def scan(blob,pool):
    req(len(blob)<64*1024*1024,'original image size')
    src,syms,body=ns48['headers'](blob)
    pre,a,_=ns48['prefix'](body,len(src))
    ma,_,_,mp=ns48['middle'](body,pre,pool);req(mp==pool,'middle boundary')
    sr,strings,sb,se=ns48['parse_pool'](body,mp,True)
    br,bytespool,bb,be=ns48['parse_pool'](body,se,False)
    suffix=ns64['Suffix'](body,be,len(src),lambda *args:None);suffix.run()
    req(suffix.r.i==len(body),'body end')
    # Audit all source-declared RawFullRows byte sections against frozen readers.
    anchors={**a,**ma,**suffix.a}
    anchors['source_id']=[a['statement_spans'][2],1,a['tags'][0]]
    anchors['driver_root']=[a['binding_identities'][2],1,a['functions'][0]]
    req(anchors['source_id'][2]-anchors['source_id'][0]==4 and anchors['driver_root'][2]-anchors['driver_root'][0]==4,'scalar section widths')
    anchors.update(strings=[mp,len(sr),sb-4],string_bytes=[sb-4,se-sb,se],
        bytes=[se,len(br),bb-4],byte_data=[bb-4,be-bb,be])
    fields=schema['raw_full_rows'];cursor=a['statement_spans'][2];bounds=[]
    for f in fields:
        name=f['field'];req(name in anchors,'unmapped raw row '+name)
        lo,n,hi=anchors[name];req(lo==cursor and lo<=hi,'section order/extent '+name);cursor=hi
        bounds.append([name,n,hi-lo])
    req(cursor==anchors['semantic'][0],'raw row end')
    # Exact known semantic wrapper plus children and tail.
    sem_fields=[f['field'] for f in schema['semantic_fields']]
    start=anchors['semantic'][0];cursor=start
    for f in sem_fields:
        if f=='scheme_callable_owner':lo,hi=start,start+8
        elif f=='scheme_callable_count':lo,hi=start+8,start+12
        else:lo,_,hi=anchors[f]
        req(lo==cursor and hi>=lo,'semantic section order');cursor=hi
    req(cursor==anchors['semantic'][2]==anchors['script_driver'][0] and anchors['script_driver'][2]==anchors['run_state'][0] and anchors['run_state'][2]==len(body),'semantic/tail endpoints')
    v=ns57['vectors'];extra=[x[0] for x in v(body,a,'extra','I')];blocks=v(body,a,'blocks','4IB3s')
    tags=v(body,a,'tags','B')
    domains={'String':len(strings),'Bytes':len(bytespool),'Location':anchors['locations'][1],
        'Expr':len(tags),'Stmt':len(tags),'Int':len(tags),'Bool':len(tags),'Pattern':a['patterns'][1],'Stage':a['stages'][1],'Value':a['values'][1]}
    scanner=Scan(extra,blocks,domains,strings,syms)
    rows={};hits=collections.Counter();held=collections.Counter();constraints=collections.Counter();roles=collections.Counter();physical={}
    frame_ranges=[]
    for kind,tk,dk in [('instruction','tags','data'),('pattern','patterns','pattern_data'),('stage','stages','stage_data'),('value','values','value_data'),('driver',None,None)]:
        if kind=='driver':entries=[(r[11],r[0],r[1]) for r in v(body,a,'driver_steps','11IB3s')]
        else:
            ts=v(body,a,tk,'B');ds=v(body,a,dk,'II');req(len(ts)==len(ds),'row count')
            entries=[(t[0],start,n) for t,(start,n) in zip(ts,ds)]
        table={r['ordinal']:r for r in schema['packed'][kind]['rows']}
        for j,(tag,start,n) in enumerate(entries):
            req(tag in table,'unknown observed tag')
            req(start<=len(extra) and n<=len(extra)-start,'row bounds')
            if n:frame_ranges.append((start,start+n,kind,j))
            row=table[tag];key=kind+'.'+row['name'];hits[key]+=1
            try:
                local,unknown=scanner.row(kind,row,start,n)
                for pos,role in local.items():
                    req(pos not in physical or physical[pos]==role,'global physical role conflict')
                    physical[pos]=role;roles[role]+=1
                constraints.update(unknown);rows[key]=rows.get(key,0)+1
            except Held as e:held[key+' -> '+str(e)]+=1
            except ValueError as e:raise ValueError(f'{kind} {row["name"]} row{j}: {e}') from e
    for j,row in enumerate(blocks):
        start,n=row[:2];req(start<=len(extra) and n<=len(extra)-start,'block extent')
        if n:frame_ranges.append((start,start+n,'block',j))
    cursor=0;gaps=0
    for l,h,k,j in sorted(frame_ranges):
        req(l>=cursor,'overlapping declared frame '+k+':'+str(j))
        gaps+=l-cursor;cursor=h
    gaps+=len(extra)-cursor
    physical_roles=collections.Counter(physical.values())
    # Actual LAB86 selected packed fixture witness positions are independently known.
    return {'image_sha':sha(blob),'body_bytes':len(body),'raw_sections':bounds,'raw_section_count':len(bounds),
       'semantic_section_count':len(sem_fields),'complete_body_boundary':True,'actual_tag_rows':sum(hits.values()),
       'fully_shape_visited_rows':sum(rows.values()),'held_rows':sum(held.values()),'all_tag_counts':dict(hits),
       'visited_tag_counts':rows,'held_variant_fields':dict(held),'word_table_count':len(extra),
       'declared_frame_gap_words':gaps,'unique_shape_visited_words':len(physical),'word_roles':dict(physical_roles),
       'logical_role_visits':dict(roles),'dependent_semantic_constraints_held':dict(constraints)},physical,a['extra'][0]+4
def inputs():
    for c,label in [('fixture','original'),('lookup','initial-negative'),('xts','scanner')]:
        for arm in 'AB':
            a=next(x for x in exe['artifacts'] if (x['case'],x['arm'],x['label'])==(c,arm,label))
            was=next(x for x in prior['arms'] if (x['case'],x['arm'],x['label'])==(c,arm,label))
            b=inspect_blob(a,'images');req(sha(b)==was['image_sha'],'LAB73 image')
            yield 'lab73-'+c,arm,b,was['pool_start']
    for c in ('xts','xld'):
        for arm in 'AB':
            was=mid_old[c][arm];paths=[p for p in (old/'cache'/(c+'-xsh-receipts')).glob('*.whole.xshprep') if sha(p.read_bytes())==was['image_sha']]
            req(len(paths)==1,'LAB28 image');yield 'lab65-'+c,arm,paths[0].read_bytes(),was['pool_start']
def main():
    out=Path(sys.argv[6]);report={'synthetic':controls(),'pairs':{}}
    for case,arm,blob,pool in inputs():
        row,positions,base=scan(blob,pool)
        if case=='lab73-fixture':
            exact=prior86['pairs'][case][arm]['ten_sites']
            expected=[r for r in exact if r['role'].startswith(('ExprError','ExprMethod'))]
            req(len(expected)==4 and all(positions.get((r['offset']-base)//4)=='String' for r in expected),'actual prior LAB86 packed reference witness')
            row['independent_lab86_packed_sites']=4
        report['pairs'].setdefault(case,{})[arm]=row
        out.write_text(json.dumps(report,indent=2)+'\n')
        print(case,arm,{k:row[k] for k in ('actual_tag_rows','fully_shape_visited_rows','held_rows','word_table_count','unique_shape_visited_words','declared_frame_gap_words')},flush=True)
if __name__=='__main__':main()
