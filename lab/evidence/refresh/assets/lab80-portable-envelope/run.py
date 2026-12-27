import hashlib,json,base64,zlib,collections,struct,sys,time
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def rd(p,h):
    b=Path(p).read_bytes()
    if sha(b)!=h:raise ValueError('prior receipt identity')
    return json.loads(b)
# First six arguments are the exact LAB73 offline examiner's original inputs,
# with its output directory replaced by our output directory; load only
# definitions before experiment main. No original command or XSH run.
prior73=Path(sys.argv[7]).read_text()
assert sha(prior73.encode())=='69123e47988fdba126d4b81c823c2e19e09dbfac11043b49c211295e69ff0378'
exec(prior73[:prior73.index("report={'pinned_execution_sha'")])
OUTPUT=Path(sys.argv[6]);OUTPUT.mkdir(mode=0o700,exist_ok=False)
OLD=Path(sys.argv[8])
mid65=rd(sys.argv[9],'c24682dc11cbc978e0807e6b9a8569b8168aefbfe822219fa849d89bbe5f2724')
names65=rd(sys.argv[10],'b6fe82093953a9b36c0d8df1bea76813eae357b0620911037910d81054ce3880')
sem65=rd(sys.argv[11],'491d3d51e078e0afc807cf7acbc6217c13f5f7433f8235db11e090e1d396b7f6')
plans65=rd(sys.argv[12],'d3e776577525a1970a8a53fb7e804a91c843b7ff4bf00eced2a50cd926319813')
plans73=rd(sys.argv[13],'6423e4e5bac4a4a98c9a37a3785f703c2c870aaee5296645eb8a27b1a45f300b')
def b64(b):return base64.b64encode(b).decode()
def raw(s):
    try:return base64.b64decode(s,validate=True)
    except Exception as e:raise ValueError('invalid base64 payload') from e
def u32(n):
    if not isinstance(n,int) or not 0<=n<2**32:raise ValueError('u32 bounds')
    return struct.pack('<I',n)
def text(s):
    b=s.encode();return u32(len(b))+b
def header_encoder(d):
    sources,syms=d['sources'],d['symbols']
    if len({x[0] for x in sources})!=len(sources) or syms!=sorted(set(syms)):raise ValueError('header duplicates/order')
    data=b'XSHIMG08'+u32(len(sources))
    for name,digest in sources:
        b=bytes.fromhex(digest)
        if len(b)!=32:raise ValueError('source digest size')
        data+=text(name)+b
    return data+u32(len(syms))+b''.join(text(s) for s in syms)
def range_encoder(d):
    values=[raw(x) for x in d['values']]
    if len(set(values))!=len(values):raise ValueError('duplicate pooled value')
    if d['utf8']:
        for v in values:v.decode('utf8')
    cursor=0;rows=[]
    for v in values:
        rows.append(u32(cursor)+u32(len(v)));cursor+=len(v)
    return u32(len(rows))+b''.join(rows)+u32(cursor)+b''.join(values)
def encoded_segment(kind,d):
    if kind=='opaque':return raw(d['bytes'])
    if kind=='header':return header_encoder(d)
    if kind=='range_pool':return range_encoder(d)
    if kind=='text32':
        return text(d['value'])
    if kind=='u32':
        return u32(d['value'])
    if kind=='canonical_default':
        if d['tag'] not in ('t','s'):raise ValueError('default tag')
        b=d['value'].encode();return d['tag'].encode()+str(len(b)).encode()+b':'+b
    raise ValueError('unsupported segment')
def read_capsule(c):
    if c['format']!='LAB80-ORIGINAL-CAPSULE/1' or c['activation'] is not False:raise ValueError('capsule format')
    h=hashlib.sha256();cursor=0;typed=opaque=0
    for seg in c['segments']:
        if seg['offset']!=cursor or seg['length']<=0:raise ValueError('capsule offset/overlap')
        b=encoded_segment(seg['kind'],seg['data'])
        if len(b)!=seg['length']:raise ValueError('capsule segment length')
        if seg['kind']=='opaque':opaque+=len(b)
        else:typed+=len(b)
        h.update(b);cursor+=len(b)
    if cursor!=c['original_size'] or h.hexdigest()!=c['original_sha']:raise ValueError('capsule digest')
    return {'sha':h.hexdigest(),'bytes':cursor,'typed_bytes':typed,'opaque_bytes':opaque,'segments':len(c['segments'])}
def forbidden_materialize(c):
    if any(s['kind']=='opaque' for s in c['segments']):raise ValueError('opaque body cannot materialize destination')
    raise ValueError('no executable materialization in this prototype')
def source_root_sources(a):
    return {i:src[0] for i,src in enumerate(a['sources']) if src[0].startswith(a['root']+'/')}
def targets_for(a):
    return ns65['source_slots'](a['sources'],a['root'])[1]
def project(t,raw_value,dst):
    if t[0] in ('module','nominal'):
        slot=t[1]
        if not 0<=slot<len(dst['sources']):raise ValueError('source slot bounds')
        source=dst['sources'][slot][0]
        if not source.startswith(dst['root']+'/'):raise ValueError('canonical owner not current root')
        return source+('.'+t[2] if t[0]=='nominal' else '')
    if t[0]=='literal':
        b=raw_value.encode()
        if sha(b)!=t[1] or len(b)!=t[2]:raise ValueError('literal bytes commitment')
        return raw_value
    raise ValueError('unknown semantic target')
def index_unique(values,kind):
    if len(set(values))!=len(values):raise ValueError(kind+' duplicate')
    return {v:i for i,v in enumerate(values)}
def field_sites(a):
    counters=collections.Counter();out={}
    for rec in a['mid']['records']:
        if rec['role']=='string_pool':continue
        role=rec['role'];df=rec['definition_id'];key=(role,df);j=counters[key];counters[key]+=1
        p,n=rec['typed_range_start'],rec['typed_range_len'];words=a['body'][p:p+n].decode()
        out[(role,df,j)]={'value':words,'offset':p,'length':n}
    return out
def name_sites(a):
    counters=collections.Counter();out={}
    # Each examiner emits deterministic ordered references; canonical per-role/row
    # occurrence ordinal matches LAB65 plan; no body-offset identity.
    for r in a['ns']['hits']+a['sem']['hits']:
        key=(r['role'],tuple(r['row']));j=counters[key];counters[key]+=1
        out[(key,j)]=r
    return out
def string_roles(a):
    # Known selected per-use String roles only. Byte identity derived from actual
    # String pool, every raw one-based index at original body offset checked.
    _,anchors,_=ns65['prefix'](a['body'],len(a['sources']))
    sites=ns65['string_sites'](a['body'],anchors,len(a['strings']))
    out={}
    for key,record in a['plan']['pool_rows'].items():
        idx=int(key)
        if idx not in sites:raise ValueError('missing selected pool row')
        for s in sites[idx]:
            k=(s['role'],tuple(s['site']))
            if k in out:raise ValueError('duplicate string site')
            out[k]=(idx,s['offset'])
    return out
def payload_and_parts(blob,root,known,mid,ns,sem,man,expect):
    sources,syms,body=ns48['headers'](blob)
    ie,k,payload,seal=ns65['env'](blob,'whole');me,_,mp,_=ns65['env'](man,'manifest')
    if ie!=me:raise ValueError('manifest executor')
    plan=ns65['build'](blob,mid,ns,sem,root,known,mp)
    if plan['plan']!=expect:raise ValueError('prior actual canonical plan mismatch')
    rows,strings,bs,be=ns48['parse_pool'](body,mid['pool_start'],True)
    br,bytespool,bbs,bbe=ns48['parse_pool'](body,be,False)
    return dict(blob=blob,sources=sources,symbols=syms,body=body,root=root,mid=mid,ns=ns,sem=sem,plan=plan,
                strings=strings,bytespool=bytespool,pool_end=be,bytes_end=bbe,
                payload_offset=len(blob)-32-len(payload),body_offset=len(blob)-32-len(body))
def capsule(a,label):
    blob=a['blob'];segments=[];segs={}
    def add(offset,kind,data):
        encoded=encoded_segment(kind,data);n=len(encoded)
        if n<=0 or offset<0 or offset+n>len(blob) or blob[offset:offset+n]!=encoded:raise ValueError('typed codec not exact: '+kind)
        if offset in segs:
            if segs[offset]['length']!=n or segs[offset]['data']!=data or segs[offset]['kind']!=kind:raise ValueError('typed offset collision')
            return
        segs[offset]={'offset':offset,'length':n,'kind':kind,'data':data}
    add(a['payload_offset'],'header',dict(sources=a['sources'],symbols=a['symbols']))
    if a['payload_offset']+segs[a['payload_offset']]['length']!=a['body_offset']:raise ValueError('header boundary')
    for rec in a['mid']['records']:
        role=rec['role']
        if role=='string_pool':continue
        pos=rec['typed_range_start'];n=rec['typed_range_len'];s=a['body'][pos:pos+n].decode()
        if role=='SchemaIdentity.module':add(a['body_offset']+pos-4,'text32',{'value':s})
        elif role in ('canonical_defaults.nominal_family','canonical_defaults.string_literal'):
            tag='t' if role.endswith('nominal_family') else 's'
            prefix=tag.encode()+str(n).encode()+b':'
            add(a['body_offset']+pos-len(prefix),'canonical_default',{'tag':tag,'value':s})
        else:raise ValueError('unselected inline field')
    add(a['body_offset']+a['mid']['pool_start'],'range_pool',{'utf8':True,'values':[b64(v) for v in a['strings']]})
    add(a['body_offset']+a['pool_end'],'range_pool',{'utf8':False,'values':[b64(v) for v in a['bytespool']]})
    if a['body_offset']+a['pool_end']+segs[a['body_offset']+a['pool_end']]['length']!=a['body_offset']+a['bytes_end']:raise ValueError('byte pool boundary')
    for r in a['ns']['hits']+a['sem']['hits']:
        add(a['body_offset']+r['offset'],'u32',{'value':r['word']})
    for key,(idx,pos) in string_roles(a).items():
        add(a['body_offset']+pos,'u32',{'value':idx+1})
    cursor=0;counts=collections.Counter()
    for at,rec in sorted(segs.items()):
        if at<cursor:raise ValueError('typed overlap')
        if at>cursor:
            segments.append({'offset':cursor,'length':at-cursor,'kind':'opaque','data':{'bytes':b64(blob[cursor:at])}})
        segments.append(rec);cursor=at+rec['length'];counts[rec['kind']]+=rec['length']
    if cursor<len(blob):segments.append({'offset':cursor,'length':len(blob)-cursor,'kind':'opaque','data':{'bytes':b64(blob[cursor:])}})
    cap={'format':'LAB80-ORIGINAL-CAPSULE/1','activation':False,'original_size':len(blob),'original_sha':sha(blob),'segments':segments}
    serialized=canon(cap);compressed=zlib.compress(serialized,6)
    dest=OUTPUT/(label+'.capsule.zlib');dest.write_bytes(compressed)
    inspect=json.loads(zlib.decompress(dest.read_bytes()));check=read_capsule(inspect)
    # Exact per-region codec, streamed full SHA including untouched opaque data.
    check.update(serialized_bytes=len(serialized),compressed_bytes=len(compressed),compressed_sha=sha(compressed),typed_region_bytes=dict(counts))
    if len(blob)!=check['typed_bytes']+check['opaque_bytes']:raise ValueError('partition size')
    if not check['opaque_bytes']:raise ValueError('unexpected whole coverage assertion')
    try:forbidden_materialize(inspect)
    except ValueError:check['opaque_materialization_refused']=True
    return check
def projection(a,b,label):
    if a['plan']['plan']!=b['plan']['plan']:raise ValueError('canonical model mismatch')
    module=targets_for(a);root=a['root'];target=b['root']
    projected_sources=[]
    for i,(name,digest) in enumerate(a['sources']):
        if name.startswith(root+'/'):
            name2=target+'/'+ns65['relative'](name,root)
        elif name.startswith('/'):raise ValueError('unsupported outside source')
        else:name2=name
        projected_sources.append((name2,digest))
    if projected_sources!=b['sources']:raise ValueError('source vector destination mismatch')
    name_targets={}
    for r in a['ns']['hits']+a['sem']['hits']:
        i=r['index'];value=a['symbols'][i];t=ns65['identity'](value,r['role'],module)
        if i in name_targets and name_targets[i]!=t:raise ValueError('canonical owner ambiguity')
        name_targets[i]=t
    projected_names=[]
    for i,v in enumerate(a['symbols']):
        if i in name_targets:projected_names.append(project(name_targets[i],v,b))
        else:projected_names.append(v)
    index_unique(projected_names,'projected name')
    new_sorted=sorted(projected_names)
    if new_sorted!=b['symbols']:raise ValueError('destination full canonical Name dictionary mismatch')
    name_index=index_unique(b['symbols'],'Name')
    name_map=[name_index[v] for v in projected_names]
    # All independently selected root Name use sites, not arbitrary words.
    sa,sb=name_sites(a),name_sites(b)
    if set(sa)!=set(sb):raise ValueError('Name typed site set mismatch')
    for key,ref in sa.items():
        dest=sb[key]
        if dest['index']!=name_map[ref['index']] or dest['word']!=2099+name_map[ref['index']]:raise ValueError('destination Name use ordinal')
    # Complete supported String-domain values projected by known mixed-role
    # partitions; identical bytes may intern together but role remains in edges.
    pool_targets=a['plan']['pool_rows'];pool_dest=index_unique(b['strings'],'String')
    values=set();rowmap=[];rows_changed=[]
    for i,rawv in enumerate(a['strings']):
        parts=pool_targets.get(i,pool_targets.get(str(i))) # JSON vs live map
        if not parts:
            new=[rawv];ts=[['opaque_spelling',sha(rawv)]]
        else:
            ts=[p['target'] for p in parts['partitions']]
            new=[project(t,rawv.decode(),b).encode() for t in ts]
        for x in new:values.add(x)
        if any(x not in pool_dest for x in new):raise ValueError('projected String value absent from genuine destination')
        mapped=[pool_dest[x] for x in new]
        if any(z!=i for z in mapped) or len(mapped)>1:rows_changed.append(dict(source_index=i,destination_indices=mapped,partition_count=len(mapped)))
        rowmap.append(dict(source_index=i,destination_indices=mapped,targets=ts))
    if values!=set(b['strings']):raise ValueError('complete destination String-domain set mismatch')
    # Byte pool has supported full exact codec; no root-bearing typed metadata
    # here in these prior censuses. Refuse if ordinary value domain differs.
    if set(a['bytespool'])!=set(b['bytespool']):raise ValueError('destination opaque Bytes-domain mismatch')
    xa,xb=string_roles(a),string_roles(b)
    if set(xa)!=set(xb):raise ValueError('String typed site set mismatch')
    for key,(i,pos) in xa.items():
        role=key[0];t=ns65['identity'](a['strings'][i].decode(),role,module)
        new=project(t,a['strings'][i].decode(),b).encode()
        j,_=xb[key]
        if pool_dest[new]!=j:raise ValueError('destination typed String ordinal')
    fa,fb=field_sites(a),field_sites(b)
    if set(fa)!=set(fb):raise ValueError('typed inline field set mismatch')
    field_rows=[]
    for key,v in fa.items():
        t=ns65['identity'](v['value'],key[0],module)
        new=project(t,v['value'],b)
        if new!=fb[key]['value']:raise ValueError('destination typed inline bytes mismatch')
        field_rows.append({'site':list(key),'identity':t,'projected_bytes':b64(new.encode()),'source_length':v['length'],'destination_length':fb[key]['length']})
    # Standalone versioned semantic data only. Source paths and actual fixed
    # string values retained locally for the no-op/domain witness, not repo.
    model={'format':'LAB80-PORTABLE-SEMANTIC/1','activation':False,'source_slots':b['plan']['plan']['source_slots'],
        'canonical_owner_source_binding':[[i,name] for i,(name,d) in enumerate(projected_sources) if name.startswith(target+'/')],
        'source_vector':projected_sources,'canonical_name_dictionary':new_sorted,
        'root_independent_logical_plan':a['plan']['plan'],'name_ordinal_map':name_map,
        'string_domain':sorted(b64(x) for x in values),'string_partition_map':rowmap,
        'typed_inline_fields':field_rows,'opaque_byte_domain_committed':sorted(sha(v) for v in a['bytespool']),
        'opaque_body_relocation':'held, no materialization'}
    serialized=canon(model);file=OUTPUT/(label+'.semantic.json');file.write_bytes(serialized+b'\n')
    assert json.loads(file.read_text())==json.loads(serialized)
    return {'standalone_format':model['format'],'semantic_sha':sha(serialized),'semantic_bytes':len(serialized),'source_count':len(projected_sources),'canonical_name_count':len(name_map),
        'canonical_name_ordinals_changed':sum(i!=j for i,j in enumerate(name_map)),'selected_name_uses':len(sa),
        'source_string_count':len(a['strings']),'destination_string_count':len(b['strings']),'complete_projected_string_domain_count':len(values),'selected_string_uses':len(xa),
        'string_rows_with_changed_or_split_ordinal':len(rows_changed),'split_rows': [x for x in rows_changed if x['partition_count']>1],
        'changed_ordinal_witnesses':rows_changed[:8],'bytes_domain_count':len(a['bytespool']),'inline_fields':len(fa),
        'inline_lengths_changed':sum(v['source_length']!=v['destination_length'] for v in field_rows),'activation':False}
def refuse(f):
    try:f()
    except (ValueError,KeyError,UnicodeError):return True
    raise AssertionError('unexpected model acceptance')
tiny={'format':'LAB80-ORIGINAL-CAPSULE/1','activation':False,'original_size':3,'original_sha':sha(b'abc'),
      'segments':[{'offset':0,'length':3,'kind':'opaque','data':{'bytes':b64(b'abc')}}]}
assert read_capsule(tiny)['opaque_bytes']==3
tests={'opaque_noop':True,'offset':refuse(lambda:read_capsule(dict(tiny,segments=[dict(tiny['segments'][0],offset=1)]))),
       'length':refuse(lambda:read_capsule(dict(tiny,segments=[dict(tiny['segments'][0],length=2)]))),
       'overlap':refuse(lambda:read_capsule(dict(tiny,segments=[tiny['segments'][0],tiny['segments'][0]]))),
       'corruption':refuse(lambda:read_capsule(dict(tiny,original_sha=sha(b'xyz')))),
       'unknown_segment':refuse(lambda:encoded_segment('unsupported',{})),
       'opaque_materialization':refuse(lambda:forbidden_materialize(tiny)),
       'duplicate_name':refuse(lambda:index_unique(['name','name'],'Name')),
       'duplicate_pool':refuse(lambda:range_encoder({'utf8':True,'values':[b64(b'a'),b64(b'a')]})),
       'malformed_pool':refuse(lambda:ns48['parse_pool'](u32(2)+u32(0)+u32(1)+u32(0)+u32(1)+u32(2)+b'ab',0,True)),
       'alias_ambiguity':refuse(lambda:ns65['identity']('/a/other/helper.xsh','DriverUse.key',{'/a/helper.xsh':1})),
       'changed_name_sort':sorted(['/a/name','/m/fixed']).index('/a/name')!=sorted(['/z/name','/m/fixed']).index('/z/name'),
       'inline_length':encoded_segment('canonical_default',{'tag':'t','value':'x'*12})==b't12:'+b'x'*12,
       'literal_preserved':project(['literal',sha(b'/a/x'),4],'/a/x',{})=='/a/x',
       'literal_tamper':refuse(lambda:project(['literal',sha(b'/a/x'),4],'/b/x',{})),
       'unbound_owner':refuse(lambda:project(['module',1],'x',{'sources':[('x','')],'root':'/b'}))}
assert all(tests.values())
def bysha(cache,suffix,digest):
    matches=[p for p in cache.glob(suffix) if sha(p.read_bytes())==digest]
    if len(matches)!=1:raise ValueError('original artifact identity unavailable')
    return matches[0].read_bytes()
def get65(case,k):
    cache=OLD/'cache'/(case+'-xsh-receipts');prev=plans65[case][k]
    blob=bysha(cache,'*.whole.xshprep',prev['image_sha']);man=bysha(cache,'*.manifest.xshprep',prev['manifest_sha'])
    root=str(OLD/'source'/case/k)
    return payload_and_parts(blob,root,[root],mid65[case][k],names65[case][k],sem65[case][k],man,prev['plan'])
def get73(case,k):
    label={'fixture':'original','lookup':'initial-negative','xts':'scanner'}[case]
    record=next(x for x in exe['artifacts'] if x['case']==case and x['arm']==k and x['label']==label)
    prev=next(x['plan'] for x in plans73['arms'] if x['case']==case and x['arm']==k and x['label']==label)
    root=str(ROOT/case/NAMES[k]);known=[str(ROOT/case/NAMES[z]) for z in NAMES] if case=='fixture' else [root]
    blob=inspect_blob(record,'images');man=inspect_blob(record,'manifests')
    m=ns48['classify_middle'](blob,[x.encode() for x in known])
    if m['role_counts'].get('outside_unclassified',0) or m['role_counts'].get('pool_untyped',0):raise ValueError('unsupported new typed root occurrence')
    n=ns57['scan'](blob,m,known);s=ns64['scan'](blob,m,known)
    return payload_and_parts(blob,root,known,m,n,s,man,prev['plan'])
report={'synthetic':tests,'alias_hold':'LAB73 actual alias source-vs-canonical owner mismatch and missing original locator manifests, no capsule relocation attempted','cases':{}}
for label,get,case in [('lab73-fixture',get73,'fixture'),('lab73-lookup',get73,'lookup'),('lab73-xts',get73,'xts'),('lab65-xts',get65,'xts'),('lab65-xld',get65,'xld')]:
    print('start',label,flush=True);row={};report['cases'][label]=row
    try:
        a=get(case,'A');b=get(case,'B')
        row['capsule_A']=capsule(a,label+'-A');row['capsule_B']=capsule(b,label+'-B')
        print(label,'capsules',row['capsule_A']['typed_bytes'],row['capsule_B']['typed_bytes'],flush=True)
        row['A_to_B']=projection(a,b,label+'-A-to-B');row['B_to_A']=projection(b,a,label+'-B-to-A')
        row['decision']='qualified supported metadata domains only; opaque body activation held'
    except Exception as e:
        row['decision']='held';row['error']=clean(e)
    print(label,row['decision'],row.get('error',''),row.get('A_to_B',{}).get('semantic_sha',''),flush=True)
    (OUTPUT/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    # Release opaque byte arrays to bound memory between genuine pairs.
    a=b=None
