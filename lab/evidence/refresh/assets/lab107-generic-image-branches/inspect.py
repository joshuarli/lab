import hashlib,json,collections,sys,struct
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def req(ok,label):
    if not ok:raise ValueError(label)
def pin(path,h):
    b=Path(path).read_bytes();req(sha(b)==h,'frozen file '+Path(path).name);return b
args=sys.argv[:]
ROOT=Path(args[1]).resolve()
execution=json.loads(pin(ROOT/'execution.json','e906b44a3e9067fc4c5fc7e7a0a33ef78cd08bc413fcdd8479048e28ffe2ecb2'))
req(execution['complete'] and len(execution['runs'])==60,'completed original campaign')
walksrc=pin(args[2],'d164d5f1f2b9746e6c3fafb63dbedb3a1b878af0ccc64b69c47646ad620e7e80').decode()
obssrc=pin(args[3],'b6f6ffd18039d4887bd3e6cc4a87f4b4cb61f29c89b29c4b0629112a532592fe').decode()
# Existing exact source-generated visitor and direct-domain controller
# definitions only; do not invoke their corpus entrypoints.
p48,p57,p64,p65,root73,analyzer73,schema94,analysis73,old28,mid48,result86,contract101,result94,out=args[4:18]
sys.argv=[args[2],p48,p57,p64,p65,root73,out,analyzer73,schema94,analysis73,old28,mid48,result86]
walk={'__name__':'lab94_definitions'};exec(walksrc[:walksrc.index("if __name__==")],walk)
sys.argv=[args[3],p48,p57,p64,p65,root73,out,analyzer73,analysis73,old28,mid48,contract101,result94]
obs={'__name__':'lab101_definitions'};exec(obssrc[:obssrc.index("if __name__==")],obs)
sys.argv=args
ns48=walk['ns48'];ns57=walk['ns57'];ns64=walk['ns64'];ns65=walk['ns65'];NONE=(2**32)-1
NAMES={'A':'A','B':'B-unequal-origin-abcdefghijklmnopqrstuv'}
def canon(obj):return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()
def owner_range(owners,start,count,role):
    req(start<=len(owners) and count<=len(owners)-start,'range owner')
    for i in range(start,start+count):
        req(owners[i] is None,'duplicate owner')
        owners[i]=role
def scan(blob,root,case):
    src,symbols,body=ns48['headers'](blob);end,a,_=ns48['prefix'](body,len(src))
    ma,_,_,pool=ns48['middle'](body,end);_,items,_,be=ns48['parse_pool'](body,pool,True)
    _,_,_,bb=ns48['parse_pool'](body,be,False)
    suffix=ns64['Suffix'](body,bb,len(src),lambda *args:None);suffix.run();req(suffix.r.i==len(body),'body endpoint')
    anchors={**a,**ma,**suffix.a};req(len(blob)<64*1024*1024,'image bound')
    def vec(name,fmt):return ns57['vectors'](body,anchors,name,fmt)
    def rows(name):
        r=ns48['Reader'](body);r.i=anchors[name][0];n=r.count()
        req(n==anchors[name][1],'section count');return r,n
    def finish(r,name):req(r.i==anchors[name][2],'section endpoint')
    packed,physical,base=walk['scan'](blob,pool)
    direct,values=obs['scan'](blob,pool,root,packed)
    def text(w):req(1<=w<=len(items) and w!=NONE,'String id');return items[w-1].decode()
    def sem_family(value):
        roots=[(i,label) for i,(label,_) in enumerate(src) if label.startswith(root+'/') and value.startswith(label+'.')]
        if value.startswith(root+'/'):
            req(len(roots)==1,'family owner source')
            i,label=roots[0];suffix=value[len(label)+1:];req(suffix.isidentifier(),'family qualified type')
            return ['source',i,suffix]
        return ['fixed',sha(value.encode()),len(value.encode())]
    # Source-defined owner discriminant for FullSealedOperation and field ranges.
    d=ns48['d'];spec=dict(ns48['DESCRIPTORS'])['scheme_operations'][1]
    r,n=rows('scheme_operations');ops=[];op_counts=collections.Counter()
    fields=vec('scheme_fields','II');seen=[None]*len(fields)
    for j,(first,second,start,count,tag,res) in enumerate(vec('scheme_types','4IB3s')):
        if tag==10:owner_range(seen,start,count,['record_type',j])
    for j in range(n):
        t=r.select(len(spec));v=d(r,spec[t]);op_counts[t]+=1
        if t==0:
            subject,result,name,families=v;start,count=families;owner_range(seen,start,count,['target_family',j])
            fam=[]
            for w,ty in fields[start:start+count]:
                req(ty==subject,'target family subject mismatch')
                raw=text(w);fam.append({'string_index':w-1,'identity':sem_family(raw),'text_sha':sha(raw.encode()),'bytes':len(raw.encode())})
            req(len({x['text_sha'] for x in fam})==count,'distinct family')
            ops.append({'tag':0,'row':j,'variant':text(name),'families':fam})
        elif t==8:
            rec,result,overrides=v;start,count=overrides;owner_range(seen,start,count,['override',j])
            ops.append({'tag':8,'row':j,'fields':[text(w) for w,_ in fields[start:start+count]]})
    finish(r,'scheme_operations');req(all(x is not None for x in seen),'unowned scheme field')
    # Union position evidence: actual parent range and tag selected child, not String.
    children=vec('scheme_schema_children','B3sII');child_owners=[None]*len(children);groups=[]
    r,n=rows('scheme_schema_expectations');sp=dict(ns48['DESCRIPTORS'])['scheme_schema_expectations']
    for j in range(n):
        value=d(r,sp);start,count=value[1];owner_range(child_owners,start,count,j)
        selected=[w for t,res,w,e in children[start:start+count] if t==9]
        if selected:
            req(count==len(selected) and selected==list(range(count)),'union ordinal parent group')
            groups.append({'parent':j,'positions':selected})
    finish(r,'scheme_schema_expectations')
    req(all(x is not None for x in child_owners),'unowned schema component')
    # Exact source ownership of materialization headers via ExprCheckedValue
    # check selector and unique plan ID; then distinct node/edge/leaf ranges.
    tags=[w[0] for w in vec('tags','B')];data=vec('data','II');extra=[w[0] for w in vec('extra','I')]
    nodes=vec('materialization_nodes','B3sIII');edges=vec('materialization_edges','II')
    leaves=vec('materialization_leaves','19I');node_seen=set();leaf_seen=set();edge_seen=set();mat=[]
    for j,(instruction,source,dest,rootnode) in enumerate(vec('value_materializations','4I')):
        req(instruction<len(tags) and tags[instruction]==66,'materialization attached ExprCheckedValue')
        at,count=data[instruction];words=extra[at:at+count]
        req(len(words)==4 and words[1]==1 and words[2]==j,'actual materialization plan ordinal')
        req(rootnode<len(nodes),'root node id')
        stack=[rootnode];kinds=collections.Counter();labels=[]
        while stack:
            i=stack.pop();req(i<len(nodes) and i not in node_seen,'materialization node shared/cycle');node_seen.add(i)
            kind,res,start,count,leaf=nodes[i];req(res==bytes(3) and start<=len(edges) and count<=len(edges)-start,'materialization node bounds')
            kinds[kind]+=1
            if kind==1:
                req(leaf<len(leaves) and leaf not in leaf_seen,'leaf owner')
                leaf_seen.add(leaf);req(leaves[leaf][0]<anchors['scheme_callable_values'][1],'relationship id')
                # FullInstantiation ranges by category; exact dependent owner
                # interpretation remains a separate verifier gate.
                domains=('call_type_arguments','call_row_arguments','call_effect_arguments','call_application_bindings','call_operation_bindings','call_method_bindings','call_wrapper_bindings','call_guard_bindings','call_guard_bindings')
                for dmn,lo,n in zip(domains,leaves[leaf][1::2],leaves[leaf][2::2]):
                    size=anchors[dmn][1];req(lo<=size and n<=size-lo,'leaf owned range bound')
            else:req(leaf==NONE,'inactive leaf')
            for edge_i in range(start,start+count):
                req(edge_i not in edge_seen,'edge owner');edge_seen.add(edge_i);w,child=edges[edge_i]
                req(child<len(nodes) and ((w!=NONE)==(kind in (2,7))),'edge role')
                if w!=NONE:labels.append(text(w))
                stack.append(child)
        mat.append({'plan':j,'instruction':instruction,'root_kind':nodes[rootnode][0],'kinds':dict(kinds),'edge_names':sorted(labels)})
    req(len(node_seen)==len(nodes) and len(leaf_seen)==len(leaves) and len(edge_seen)==len(edges),'materialization orphan')
    # The unchanged A literal is independently located in the decoded pool,
    # then its semantic use sites are bound by typed ExprStr/ValueStr codecs.
    literal_rows=[]
    if case=='family':
        literal=str(ROOT/'family'/NAMES['A']/'first.xsh')+'.Choice'
        literal_ids=[i for i,b in enumerate(items) if b==literal.encode()]
        raw_sites=ns65['string_sites'](body,a,len(items))
        for i in literal_ids:
            lit_sites=[x for x in raw_sites[i] if x['role'] in ('ExprStr.literal','FullValueTag.Str.literal')]
            family_sites=[x['row'] for x in ops if x['tag']==0 and any(f['string_index']==i for f in x['families'])]
            literal_rows.append({'id':i,'sha':sha(items[i]),'literal_sites':len(lit_sites),'family_rows':family_sites})
    counts={k:anchors[k][1] for k in ('schemes','scheme_types','scheme_fields','scheme_validations','scheme_operations','scheme_application_arguments','scheme_schema_children','value_materializations','materialization_nodes','materialization_edges','materialization_leaves','scheme_callable_values','call_instantiations','call_row_fields','scheme_body_facts')}
    return {'image_sha':sha(blob),'body_bytes':len(body),'pool_rows':len(items),'counts':counts,
            'packed':{k:packed[k] for k in ('actual_tag_rows','fully_shape_visited_rows','held_rows','held_variant_fields','word_table_count','unique_shape_visited_words','declared_frame_gap_words')},
            'direct':direct,'operation_tags':dict(op_counts),'source_qualified_family_ops':ops,'union_groups':groups,'materialization_plans':mat,'literal_pool_rows':literal_rows},values
def main():
    report={'execution_sha':sha((ROOT/'execution.json').read_bytes()),'activation':False,'pairs':{}}
    vals={}
    for original in execution['artifacts']:
        c,k=original['case'],original['arm']
        if not original['images']:continue
        req(len(original['images'])==1 and len(original['manifests'])==1,'original cardinality')
        row=original['images'][0];p=ROOT/'artifacts'/c/k/row['file'];blob=pin(p,row['sha']);req(len(blob)==row['bytes'],'image bytes')
        m=original['manifests'][0];manifest=pin(p.with_name(m['file']),m['sha']);req(len(manifest)==m['bytes'],'manifest bytes')
        pair=report['pairs'].setdefault(c,{})
        try:r,values=scan(blob,str(ROOT/c/NAMES[k]),c)
        except (ValueError,walk['Held'],AssertionError) as e:
            pair[k]={'image_sha':row['sha'],'status':'held independent decoder','error':str(e)}
        else:
            r['status']='decoded bounded original';pair[k]=r
            if k=='A':vals[c]=values
            elif c in vals:
                a=pair['A'];before=vals.pop(c)
                pair['selected_semantic_equal']=before==values
                pair['same_branch_counts']=a['counts']==r['counts']
                pair['same_typed_opaque_coverage']=a['packed']==r['packed']
        Path(out).write_text(json.dumps(report,indent=2)+'\n')
        print(c,k,pair[k]['status'],pair[k].get('counts',pair[k].get('error')),flush=True)
if __name__=='__main__':main()
