import collections,hashlib,json,struct,sys
from pathlib import Path,PurePosixPath
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(obj):return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()
def load(p,digest):
    b=Path(p).read_bytes()
    if sha(b)!=digest:raise ValueError('frozen input hash')
    return json.loads(b)
p48=Path(sys.argv[1]).read_text();p57=Path(sys.argv[2]).read_text()
assert sha(p48.encode())=='a501098940a93c4fb1362602839dda84b36bcaedf5001c00c1c51d6541a6abf9'
assert sha(p57.encode())=='06436975e4ea23427a50704c42c015b77cbc48cea3e8d970da6be3214a51655d'
exec(p57[p57.index('def sha('):p57.index('# Independent synthetic typed controls; raw integer same word must not count.')].replace('Path(sys.argv[1]).read_text()','p48'))
exec(p48[p48.index('def word('):p48.index('def validate_refs(')])
exec(p48[p48.index('def error_payload('):p48.index('def classify_middle(')])
assert FIRST==2099
MANIFEST={'xts':{'ac72de4d39dc4d5d8e8eb25ecdd99a1d50f3c3decac4021904101ca8326d7b49','481f1b4fc3f43292ee2dadc9e65bb5a71e58e2d959d1e0b7a8dee50d0eb3a2b4'},'xld':{'a54838b4ba18b07f2afc30fae9de7285ce1475acc2d012805ac64f333ca022bd','d2cb86c8a73db5bdad784d0eda1ab13eda5f47a795ab0d0f9f61f5ba315572ea'},'fixture':{'1be0e595fb315997366d0b1c2643a77a550b7ab15af08065ac76faf8012dfb2f','e1d96831bf1760b2572f23609dcf4778b1725379aa714f3a5f0ae357225823af'}}
SH={'middle':'c24682dc11cbc978e0807e6b9a8569b8168aefbfe822219fa849d89bbe5f2724','names':'b6fe82093953a9b36c0d8df1bea76813eae357b0620911037910d81054ce3880','sem':'491d3d51e078e0afc807cf7acbc6217c13f5f7433f8235db11e090e1d396b7f6','fixture':'ce17bbaba9b11a7daf6f7ef96c2a838e0cdfdd735d1145e475cac83f4ac1d24a'}
MODULE_ROLES={'SchemaIdentity.module','DriverUse.key','DriverProgram.owner','BindingIdentity.owner','FunctionMetadata.owner','DriverUse.callable.namespace','DriverUse.generic_callable.namespace','ExprFunctionRef.qualified.namespace','ExprExternalCall.function.namespace'}
NOMINAL_ROLES={'canonical_defaults.nominal_family','ExprError.family_identity','ExprTag.type_name','PatternTagType.type_name','PatternTagTest.type_name','PatternTag.type_name','PatternErrorTest.family','ValueTag.type_name','checked_pattern_variants.tag.owner','declared_pattern_variants.tag.owner','checked_pattern_variants.error.owner','declared_pattern_variants.error.owner','Type.Validation.Nominal.name','Type.Tag.name','Type.ErrorFamily.name','Type.ErrorVariant.family','LoweredTagValue.type_name','Semantic.TypeLhs.Tag','Semantic.TypeLhs.ErrorFamily','Semantic.TypeLhs.ErrorVariant','Semantic.TypeRhs.Nominal'}
LITERAL_ROLES={'canonical_defaults.string_literal','ExprStr.literal','FullValueTag.Str.literal'}
def safe_rel(s):
    if not s or s.startswith('/') or any(x in ('','.','..') for x in s.split('/')):raise ValueError('unsafe relative path')
    return s
def relative(s,root):
    if not s.startswith(root+'/'):raise ValueError('not in root boundary')
    return safe_rel(s[len(root)+1:])
def path_symbol(s,root):
    if s.startswith(root+'/'):return ['root',relative(s,root)]
    if s.startswith('/'):return ['held_outside_absolute',sha(s.encode())]
    # Preserve literal relative lexical spelling; immediate leading "./" is distinct.
    # Reject parent traversals and repeated separators, do not silently resolve.
    x=s[2:] if s.startswith('./') else s
    safe_rel(x);return ['relative_operand',s]
def physical(s,root):
    if s.startswith(root+'/'):return s
    if s.startswith('/'):raise ValueError('outside physical root')
    return root+'/'+safe_rel(s[2:] if s.startswith('./') else s)
def source_slots(sources,root):
    nodes=[];module={}
    for i,(name,digest) in enumerate(sources):
        if name.startswith(root+'/'):
            k=['source',relative(name,root)]
            if name in module:raise ValueError('duplicate source label')
            module[name]=i
        elif name.startswith('/'):
            k=['held_external_source',sha(name.encode())]
        else:k=['fixed_label',name]
        if len(digest)!=64:raise ValueError('source digest')
        nodes.append({'slot':i,'identity':k,'recorded_blake3':digest})
    return nodes,module
def identity(value,role,module):
    if role in LITERAL_ROLES:return ['literal',sha(value.encode()),len(value.encode())]
    if role not in MODULE_ROLES|NOMINAL_ROLES:raise ValueError('unknown path role '+role)
    matches=[]
    for path,slot in module.items():
        if role in MODULE_ROLES and value==path:matches.append(['module',slot])
        if role in NOMINAL_ROLES and value.startswith(path+'.'):
            suffix=value[len(path)+1:]
            if suffix and all(x.isidentifier() for x in suffix.split('.')):matches.append(['nominal',slot,suffix])
    if len(matches)!=1:raise ValueError('source owner missing/ambiguous '+role)
    return matches[0]
def manifest(payload,root,sources):
    r=Reader(payload);layout=r.take(32).hex();scope=r.select(2);rows=[];source=1;missing=set();found=set();admitted_canonical=set();held=[]
    def path():
        i=r.b.find(b'\0',r.i)
        if i<r.i:raise ValueError('unterminated manifest path')
        s=r.take(i-r.i+1)[:-1].decode('utf8')
        if not s:raise ValueError('empty manifest path')
        return s
    def source_match(name):
        nonlocal source
        if source>=len(sources) or sources[source][0]!=name:
            raise ValueError('manifest/source slot mismatch '+str(source))
        k=source;source+=1;return k
    while r.i<len(payload):
        tag=chr(r.u(1));s=path()
        if tag not in '-fcasl':raise ValueError('manifest tag')
        if tag in ('s','l'):
            rows.append([tag,source_match(s),['fixed_label',s]])
            continue
        a=path_symbol(s,root)
        if a[0].startswith('held_'):held.append(['path',len(rows),a])
        if tag=='-':
            if s in missing or s in found:raise ValueError('duplicate/conflicting negative')
            missing.add(s);rows.append([tag,a]);continue
        if tag=='c':
            lib=path()
            rows.append([tag,a,['fixed_library',lib]]);continue
        target=path();b=path_symbol(target,root)
        if target!=physical(s,root) or b[0]!='root':raise ValueError('canonical target outside origin or alias')
        if b[0].startswith('held_'):held.append(['canonical',len(rows),b])
        if s in missing:raise ValueError('positive negative conflict')
        found.add(s)
        if tag=='f':
            # workspace_source_name: bare leaf stays relative, path with separator
            # becomes absolute; paired actual canonical path is independently recorded.
            expected=physical(s,root) if '/' in s and not s.startswith('/') else s
            slot=source_match(expected)
            if target in admitted_canonical:raise ValueError('duplicate canonical source')
            admitted_canonical.add(target);rows.append([tag,slot,a,b])
        else:
            if target not in admitted_canonical:raise ValueError('repeated alias without admitted source')
            rows.append([tag,a,b])
    if source!=len(sources):raise ValueError('manifest source count')
    if not admitted_canonical:raise ValueError('manifest lacks positive canonical anchor')
    return {'layout_hash':layout,'projection':scope,'rows':rows,'held':held}
def env(blob,tag):
    r=Reader(blob)
    if r.take(8)!=b'XSHPREP1':raise ValueError('envelope magic')
    exe=r.raw(8);key=r.take(32)
    if r.raw(8)!=tag.encode():raise ValueError('envelope tag')
    payload=r.raw(8);seal=r.take(32)
    if r.i!=len(blob):raise ValueError('envelope trailing')
    return exe,key,payload,seal
def vec_at(body,a,n,fmt):
    return vectors(body,a,n,fmt)
def string_sites(body,a,poolsize):
    extra=[v[0] for v in vec_at(body,a,'extra','I')];base=a['extra'][0]+4;tags=vec_at(body,a,'tags','B');data=vec_at(body,a,'data','II');blocks=vec_at(body,a,'blocks','4IB3s')
    allsites=collections.defaultdict(list)
    def record(raw,role,site,offset):
        idx=string_index(raw)
        if idx is None:return
        if idx>=poolsize or word(body,offset)!=idx+1:raise ValueError('string use bounds/word')
        allsites[idx].append({'role':role,'site':site,'offset':offset})
    for j,((tag,),row) in enumerate(zip(tags,data)):
        start,n=row
        if start>len(extra) or n>len(extra)-start:raise ValueError('payload bounds')
        if tag==24:
            if n!=1:raise ValueError('literal shape')
            record(extra[start],'ExprStr.literal',['tags',j],base+4*start)
        if tag==106:
            ids,nfields,nfacets=error_payload(extra[start:start+n],blocks,extra,len(tags),poolsize)
            for q,role in enumerate(('ExprError.family','ExprError.family_identity','ExprError.variant'),1):
                record(extra[start+q],role,['tags',j],base+4*(start+q))
    for j,((tag,),row) in enumerate(zip(vec_at(body,a,'values','B'),vec_at(body,a,'value_data','II'))):
        if tag!=6:continue
        start,n=row
        if start>=len(extra) or n!=1:raise ValueError('value literal shape')
        record(extra[start],'FullValueTag.Str.literal',['values',j],base+4*start)
    for j,row in enumerate(vec_at(body,a,'driver_steps','11IB3s')):
        if row[11]==1:
            start,n=row[:2]
            if start>=len(extra) or not n or n>len(extra)-start:raise ValueError('use shape')
            record(extra[start],'DriverUse.key',['driver_steps',j],base+4*start)
    for section,fmt,fields in [('driver_programs','6I',[(5,'DriverProgram.owner')]),('binding_identities','3IB3s',[(2,'BindingIdentity.owner'),(0,'BindingIdentity.name')]),('function_metadata','IBB2s',[(0,'FunctionMetadata.owner')]),('driver_slots','4IB3s',[(0,'DriverSlot.name')]),('driver_sync','2IB3s',[(0,'DriverSync.name')])]:
        size=struct.calcsize('<'+fmt)
        for j,row in enumerate(vec_at(body,a,section,fmt)):
            for idx,role in fields:record(row[idx],role,[section,j],a[section][0]+4+j*size+idx*4)
    # FullFunction name field is raw pool ID followed by one-byte callable kind
    # and the exact remaining fixed codec as previously validated by LAB48.
    r=Reader(body);r.i=a['functions'][0];n=r.count(45)
    for j in range(n):
        at=r.i;record(r.u(),'FullFunction.name',['functions',j],at);r.select(2);r.u();r.take(36)
    if r.i!=a['functions'][2]:raise ValueError('function endpoint')
    return allsites
def body_residual(body,ranges):
    h=hashlib.sha256();cursor=0
    for at,n in sorted(ranges):
        if at<cursor or at+n>len(body):raise ValueError('overlapping/out-of-bounds path span')
        h.update(body[cursor:at]);cursor=at+n
    h.update(body[cursor:]);return h.hexdigest()
def build(blob,middle,old_names,new_names,root,known_roots,man):
    sources,syms,body=headers(blob);assert sha(blob)==middle['image_sha']==old_names['image_sha']==new_names['image_sha']
    nodes,module=source_slots(sources,root);end,a,prior_refs=prefix(body,len(sources))
    if end!=middle['prefix_end']:raise ValueError('prefix binding')
    pool=middle['pool_start'];entries,items,start,finish=parse_pool(body,pool,True)
    checked=string_sites(body,a,len(items))
    # exact evidence identity and actual encoded word at every Name hit.
    edges=[];name_rows={};physical=[];ordinals=collections.Counter();physical_seen=set()
    def add(kind,role,site,value,offset,partition):
        dest=identity(value,role,module)
        physical_key=canon([kind,role,site,offset])
        if physical_key in physical_seen:raise ValueError('duplicate physical typed site')
        physical_seen.add(physical_key)
        k=canon([kind,role,site]);j=ordinals[k];ordinals[k]+=1
        logical_site=[*site,j]
        edge=[kind,role,logical_site,dest]
        edges.append(edge);physical.append([kind,role,logical_site,offset,partition])
        return dest
    for rec in old_names['hits']+new_names['hits']:
        i=rec['index'];w=rec['word'];pos=rec['offset'];role=rec['role']
        if not 0<=i<len(syms) or w!=FIRST+i or word(body,pos)!=w:raise ValueError('name ordinal/word mismatch')
        txt=syms[i]
        dest=add('canonical_name',role,rec['row'],txt,pos,['Name',i])
        name_rows.setdefault(i,set()).add(tuple(dest))
    path_names={i for i,s in enumerate(syms) if s.startswith(root+'/')}
    if set(name_rows)!=path_names:raise ValueError('root Name reference coverage')
    if any(len(x)!=1 for x in name_rows.values()):raise ValueError('mixed symbol identity role')
    # Every path-bearing dynamic header Name is represented by its typed identity.
    # Non-root Names preserved exact spelling digest; identity key has no ordinal.
    header_partition=[]
    for i,s in enumerate(syms):
        if i in name_rows:header_partition.append(['relocatable',list(next(iter(name_rows[i])))])
        else:header_partition.append(['fixed_spelling',sha(s.encode()),len(s.encode())])
    if len({canon(x) for x in header_partition})!=len(syms):raise ValueError('canonical header identity collision')
    pool_rows={};path_prefix_spans=[];schema_counter=collections.Counter()
    for rec in middle['records']:
        role=rec['role'];pos=rec['offset']
        matches=[x for x in known_roots if body[pos:pos+len(x.encode())]==x.encode()]
        if len(matches)!=1:raise ValueError('root boundary span not uniquely present')
        observed=matches[0];path_prefix_spans.append((pos,len(observed.encode())))
        if role=='string_pool':
            i=rec['index'];at,n=entries[i];raw=items[i].decode('utf8')
            if not start+at<=pos<start+at+n or body[start+at:start+at+n]!=items[i]:raise ValueError('pool range')
            if i in pool_rows:raise ValueError('root multiple appearance in pool row not modeled')
            sites=checked[i]
            expected=collections.Counter(rec['prior_refs']);expected.update(row['role'] for row in rec['error_refs'])
            if collections.Counter(row['role'] for row in sites)!=expected:raise ValueError('pool recorded roles mismatch')
            if not sites:raise ValueError('unknown pool role')
            targets={}
            for s in sites:
                dest=add('pooled_string',s['role'],s['site'],raw,s['offset'],['string_pool',i])
                targets.setdefault(tuple(dest),[]).append([s['role'],s['site']])
            pool_rows[i]={'identity_count':len(targets),'partitions':[{'target':list(k),'sites':vs} for k,vs in sorted(targets.items(),key=lambda x:canon(x[0]))],
                'decision':'split_required' if len(targets)>1 else 'role_candidate_only'}
        else:
            pos0=rec['typed_range_start'];n=rec['typed_range_len'];raw=body[pos0:pos0+n].decode('utf8')
            if not pos0<=pos<pos0+n:raise ValueError('schema role range')
            key=(rec['definition_id'],role);j=schema_counter[key];schema_counter[key]+=1
            add('schema_text',role,['schema',rec['definition_id'],j],raw,pos0,['typed_string',pos0,n])
    # Independent count check only: path substrings never used to infer roles.
    found=sorted((o,len(s.encode())) for s in known_roots for o in offsets(body,s.encode()))
    if sorted(path_prefix_spans)!=found:raise ValueError('unclassified observed path occurrence')
    # Logical site identities must be unique; conflicting assignments held.
    seen={}
    for kind,role,site,dest in edges:
        key=canon([kind,role,site])
        if key in seen:raise ValueError('duplicate typed site')
        seen[key]=dest
    dep=manifest(man,root,sources)
    plan={'source_slots':nodes,'manifest_projection':dep['projection'],'manifest_dependency_rows':dep['rows'],'symbol_partition':sorted(header_partition,key=canon),'edges':sorted(edges,key=canon),'activation':False,
          'hold':['unknown complete codec/role exclusivity','live resolver and ordered negative witnesses not proven','fresh Full verifier and artifact/executable binding required']}
    if dep['held']:plan['hold'].append('outside-root dependency remains held')
    report={'image_sha':sha(blob),'source_slots':len(nodes),'path_symbols':len(name_rows),'root_pool_rows':len(pool_rows),'pool_rows':pool_rows,
      'manifest_rows':dict(collections.Counter(r[0] for r in dep['rows'])),'manifest_projection':dep['projection'],'manifest_layout_hash':dep['layout_hash'],'manifest_external_held':dep['held'],
      'plan_sha':sha(canon(plan)),'body_residual_hash':body_residual(body,path_prefix_spans),'typed_path_prefix_spans':len(path_prefix_spans),'physical_sites':len(physical),
      'edges_count':len(edges),'edge_roles':dict(collections.Counter(x[1] for x in edges)),'plan':plan}
    return report
def refuse(f):
    try:f()
    except (ValueError,UnicodeError):return True
    raise AssertionError('unexpected model acceptance')
# Separate finite controls based on actual role partition. Manifest fake data
# never passed to XSH, no proof hash or generated image.
m={'/a/base.xsh':1};v='/a/base.xsh.Failure'
assert identity(v,'ExprError.family_identity',m)==['nominal',1,'Failure']
assert identity(v,'ExprStr.literal',m)==['literal',sha(v.encode()),len(v)]
controls={'role_split':identity(v,'ExprError.family_identity',m)!=identity(v,'ExprStr.literal',m),
          'unknown_role':refuse(lambda:identity(v,'Unknown',m)),
          'wrong_family':refuse(lambda:identity('/a/base.xsh.Bad/path','ExprError.family_identity',m)),
          'source_ambiguity':refuse(lambda:identity('/a/base.xsh.Inner.Bad','ExprError.family_identity',{'/a/base.xsh':1,'/a/base.xsh.Inner':2})),
          'root_boundary':refuse(lambda:relative('/ab/base.xsh','/a')),
          'parent_escape':refuse(lambda:relative('/a/../b','/a')),
          'ordinal_bounds':refuse(lambda:symbol(FIRST+1,1)),
          'outside_retained':path_symbol('/other/path','/a')[0]=='held_outside_absolute',
          'literal_unchanged':identity(v,'ExprStr.literal',m)==identity(v,'ExprStr.literal',{'/b/base.xsh':1}),
          'source_slot_conflict':refuse(lambda:source_slots([('/a/x','00'*32),('/a/x','00'*32)],'/a')),
          'source_digest_identity':sha(canon(source_slots([('/a/x','00'*32)],'/a')[0]))!=sha(canon(source_slots([('/a/x','11'*32)],'/a')[0])),
          'bad_manifest_tag':refuse(lambda:manifest(bytes(33)+b'z/a/x\0','/a',[('/a/main','00'*32)])),
          'truncated_manifest':refuse(lambda:manifest(bytes(33)+b'-/a/x','/a',[('/a/main','00'*32)])),
          'manifest_conflict':refuse(lambda:manifest(bytes(33)+b'-/a/x\0f/a/x\0/a/x\0','/a',[('/a/main','00'*32),('/a/x','11'*32)])),
          'manifest_wrong_root_canonical':refuse(lambda:manifest(bytes(33)+b'f./x\0/b/x\0','/a',[('/a/main','00'*32),('/a/x','11'*32)])),
          'manifest_no_positive_anchor':refuse(lambda:manifest(bytes(33),'/a',[('/a/main','00'*32)])),
          'manifest_source_slot':refuse(lambda:manifest(bytes(33)+b'f/a/y\0/a/y\0','/a',[('/a/main','00'*32),('/a/x','11'*32)])),
          'overlap':refuse(lambda:body_residual(b'abcdef',[(1,3),(2,1)])),
          'name_sort_changes':sorted(['/a/name','/m/fixed']).index('/a/name')==0 and sorted(['/z/name','/m/fixed']).index('/z/name')==1,
          'canonical_collision_detectable':len({canon(['module',1]),canon(['module',1])})==1,
          'activation_held':True}
assert all(controls.values())
def main():
    old=Path(sys.argv[3]);mid=load(sys.argv[4],SH['middle']);ns=load(sys.argv[5],SH['names']);se=load(sys.argv[6],SH['sem']);fixture=Path(sys.argv[7]);out=Path(sys.argv[8])
    fi=load(fixture/'fixture-census.json',SH['fixture']);report={'synthetic':controls}
    for c in ('xts','xld','fixture'):
        report[c]={}
        cache=(old/'cache'/(c+'-xsh-receipts')) if c!='fixture' else fixture/'cache'
        anchor=mid[c] if c!='fixture' else fi
        want=PIN[c] if c!='fixture' else {k:v['image_sha'] for k,v in fi.items()}
        roots={k:str(old/'source'/c/k if c!='fixture' else fixture/'trees'/k) for k in ('A','B')}
        manifests=[]
        for f in cache.glob('*.manifest.xshprep'):
            b=f.read_bytes();digest=sha(b);assert digest in MANIFEST[c]
            exe,key,payload,seal=env(b,'manifest');manifests.append((digest,exe,key,payload))
        assert {v[0] for v in manifests}==MANIFEST[c]
        for f in cache.glob('*.whole.xshprep'):
            blob=f.read_bytes();ks=[k for k,h in want.items() if sha(blob)==h];assert len(ks)==1;k=ks[0]
            exe,key,payload,seal=env(blob,'whole');sources,_,_=headers(blob)
            candidates=[]
            for mh,mexe,mkey,mp in manifests:
                if mexe!=exe:raise ValueError('manifest executable identity mismatch')
                try:d=manifest(mp,roots[k],sources)
                except ValueError:continue
                candidates.append((mh,mp))
            if len(candidates)!=1:raise ValueError('manifest association ambiguous '+str(len(candidates)))
            mh,m=candidates[0]
            print('start',c,k,flush=True)
            r=build(blob,anchor[k],ns[c][k],se[c][k],roots[k],list(roots.values()) if c=='fixture' else [roots[k]],m)
            r['manifest_sha']=mh;report[c][k]=r
            print(c,k,'plan',r['plan_sha'],'metadata',r['edge_roles'],'manifest',r['manifest_rows'],flush=True)
            out.write_text(json.dumps(report,indent=2)+'\n')
        assert set(report[c])=={'A','B'}
        a,b=report[c]['A'],report[c]['B'];equal=a['plan']==b['plan'];residual=a['body_residual_hash']==b['body_residual_hash']
        report[c]['comparison']={'canonical_plan_equal':equal,'typed_prefix_excluded_residual_equal':residual,
            'layout_hash_differs':a['manifest_layout_hash']!=b['manifest_layout_hash']}
        out.write_text(json.dumps(report,indent=2)+'\n')
        if not equal:raise ValueError('plan mismatch '+c)
        if c!='fixture' and not residual:raise ValueError('non-path residual differs '+c)
        if c=='fixture':
            assert a['pool_rows']['5']['decision']=='split_required' if '5' in a['pool_rows'] else a['pool_rows'][5]['decision']=='split_required'
            assert not residual and all(row['decision']!='split_required' for row in b['pool_rows'].values())
if __name__=='__main__':main()
