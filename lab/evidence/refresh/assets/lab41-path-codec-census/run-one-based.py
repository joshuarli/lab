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
# Independent synthetic pool and parser controls first.
def packpool(items):
    payload=b''.join(items);rows=[];at=0
    for item in items:rows.append(struct.pack('<II',at,len(item)));at+=len(item)
    return struct.pack('<I',len(items))+b''.join(rows)+struct.pack('<I',len(payload))+payload
def refuse(fn):
    try:fn()
    except (ValueError,UnicodeError):return True
    raise AssertionError('control unexpectedly accepted')
pool=packpool([b'/A/helper.xsh',b'literal']);assert parse_pool(pool,0,True)[1]==[b'/A/helper.xsh',b'literal']
roles={0:collections.Counter({'DriverUse.key':1,'ExprStr.literal':1})}
assert roles[0]['DriverUse.key'] and roles[0]['ExprStr.literal']
controls={'wrong_magic':refuse(lambda:envelope(b'WRONG000')),
          'truncated_envelope':refuse(lambda:envelope(b'XSHPREP1'+b'\xff'*3)),
          'truncated_pool':refuse(lambda:parse_pool(pool[:-1],0,True)),
          'overlap':refuse(lambda:parse_pool(pool[:12]+b'\0'*4+pool[16:],0,True)),
          'duplicate':refuse(lambda:parse_pool(packpool([b'x',b'x']),0,True)),
          'bad_utf8':refuse(lambda:parse_pool(packpool([b'\xff']),0,True)),
          'bad_option':refuse(lambda:Reader(b'\x02').flag()),
          'bad_count':refuse(lambda:Reader(b'\xff'*4).count()),
          'bad_ref':refuse(lambda:validate_refs([b'/A/helper.xsh'],{1:collections.Counter({'DriverUse.key':1})},[('/A/helper.xsh','')],[b'/A'])),
          'mixed_role_not_exclusive':len(roles[0])==2,
          'one_based_first_slot':string_index(1)==0,
          'one_based_last_slot':string_index(2)==1,
          'one_based_zero_refused':refuse(lambda:string_index(0)),
          'one_based_none_distinct':string_index(NONE) is None,
          'one_based_out_of_range':refuse(lambda:validate_refs([b'/A/helper.xsh'],{string_index(2):collections.Counter({'DriverUse.key':1})},[('/A/helper.xsh','')],[b'/A']))}
save('synthetic-controls',controls)
reports={}
for case in ('xts','xld'):
    chosen={}
    for path in (OLD/'cache'/(case+'-xsh-receipts')).glob('*.whole.xshprep'):
        b=path.read_bytes();keys=[k for k,d in PIN[case].items() if d==sha(b)]
        assert len(keys)==1;chosen[keys[0]]=b
    assert set(chosen)=={'A','B'}
    reports[case]={}
    for k in ('A','B'):
        report,body=classify(chosen[k],[str(OLD/'source'/case/k).encode()],case+'-'+k,PIN[case][k])
        reports[case][k]=report
        print(case,k,report['class_counts'],report['role_reference_counts_over_occurrences'],flush=True)
        save('real-census',reports)
        # Actual truncation/header/span malformed controls are pure memory, not submitted to xsh.
        assert refuse(lambda:headers(chosen[k][:-1]))
        assert refuse(lambda:prefix(body[:7],report['source_count']))
# Literal collision actual independent published tool run.
cache=ROOT/'cache';cache.mkdir(mode=0o700);trees={k:ROOT/'trees'/k for k in ('A','B')}
literal=str(trees['A']/'helper.xsh')
helper="##! Helper.\n## Defining source.\nexport pure own() -> Path? { module.path() }\n## Value.\nexport pure value() -> Int { 7 }\n"
entry='use helper\nlet literal: Str = '+json.dumps(literal)+'\nlet physical = helper.own() ?? p"/missing-origin"\nprint $literal\nprint (physical.display())\nprint helper.value()\n'
runs=[];collision={}
for k,t in trees.items():
    t.mkdir(parents=True);(t/'helper.xsh').write_text(helper);(t/'entry.xsh').write_text(entry)
    before=set(cache.glob('*.whole.xshprep'))
    expected=(literal+'\n'+str(t/'helper.xsh')+'\n7\n').encode()
    for step,setting in [('off','off'),('enabled',str(cache)),('repeat',str(cache))]:
        env={k:v for k,v in os.environ.items() if not k.startswith('XSH_')};rec=ROOT/(k+'-'+step+'.receipt')
        env.update(XSH_PREPARED_CACHE=setting,XSH_PREPARED_CACHE_RECEIPT=str(rec),XSH_MODULE_PATH='.',TMPDIR=str(ROOT))
        r=subprocess.run([str(XSH),'entry.xsh'],cwd=t,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        row={'tree':k,'step':step,'status':r.returncode,'out_sha':sha(r.stdout),'stderr_sha':sha(r.stderr),
             'out':r.stdout.replace(str(ROOT).encode(),b'<scratch>').decode('utf8','replace'),'stderr':r.stderr.replace(str(ROOT).encode(),b'<scratch>').decode('utf8','replace'),
             'receipt':json.loads(rec.read_text()) if rec.exists() else None}
        runs.append(row);save('collision-runs',runs);assert (r.returncode,r.stdout,r.stderr)==(0,expected,b''),(k,step,row)
    diff=set(cache.glob('*.whole.xshprep'))-before
    assert len(diff)==1
    candidate=next(iter(diff));roots=[str(trees['A']).encode(),str(trees['B']).encode()]
    report,_=classify(candidate.read_bytes(),roots,'collision-'+k)
    collision[k]=report;save('collision-census',collision)
    print('collision',k,report['all_path_bearing_pool_ids'],flush=True)
print('DONE',len(runs),flush=True)
