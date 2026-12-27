#!/usr/bin/env python3
"""Bounded immutable owner-view model; no XSH checker substate or cache reuse."""
import dataclasses as dc
import hashlib,json,pathlib,sys
from collections import Counter,defaultdict
from types import MappingProxyType
from dataclasses import dataclass
P=pathlib.Path
W=P.cwd()/'lab78-owner-views'
raw=(W.parent/'lab74-preparation-shape/raw/graph4201-4/stdout').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='a9537344a514690b992bbcc16fc270536703a34d4d3a1692f5744dde57add0d8'
shape=(W.parent/'lab74-preparation-shape/raw/shape4201.json').read_bytes()
assert hashlib.sha256(shape).hexdigest()=='1e1482183102adee17a23a5d97dc047acd2c427c6e4b339bf485c3d361ade2c3'
assert int(next(s.split()[1] for s in P('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))>=1572864
graph=json.loads(raw)
root='src/cli/main.xsh'
edges={x['path']:tuple(y['path'] for y in x['imports'] if y['resolution']=='file') for x in graph['modules']}
assert len(edges)==73 and sum(map(len,edges.values()))==544
def order(edges0):
    done=set();active=set();out=[]
    def dfs(n):
        if n in active: raise ValueError('unexpected source cycle')
        if n in done:return
        active.add(n)
        for dep in sorted(set(edges0[n])):dfs(dep)
        active.remove(n);done.add(n);out.append(n)
    dfs(root);assert set(out)==set(edges0)
    return tuple(out)
ORDER=order(edges)
def closure(n,edges0=edges):
    seen=set();pending=[n]
    while pending:
        k=pending.pop()
        if k not in seen:seen.add(k);pending.extend(edges0[k])
    return seen
closures={n:closure(n) for n in ORDER}
assert sum(map(len,closures.values()))==1190
scopes={n:tuple(x for x in ORDER if x in closures[n] and x!=n)+(n,) for n in ORDER}
IDS={n:i+1 for i,n in enumerate(ORDER)}
ROLE={n:('entry' if n==root else 'user') for n in ORDER}
DIAG=('regex','const_diag','wire_diag')
MAP=('decl','binding','assignment','seed','ctor_def','instance','const','wire','refs')
PREFIX=('signature','effect','origin')
ARGS=('args',)
class Refused(Exception): pass
def need(ok,msg):
    if not ok:raise Refused(msg)
@dataclass(frozen=True)
class Context:
    arena:str
    domain:str
    options:tuple[str,...]
@dataclass(frozen=True)
class Row:
    family:str
    key:tuple
    value:tuple
    origin:int
@dataclass(frozen=True)
class Owner:
    path:str
    context:Context
    role:str
    rows:tuple[Row,...]
    active_local_state:bool=False
def span(s,i):return (s,i,i+1)
def validspan(s):return isinstance(s,tuple) and len(s)==3 and all(type(i)is int for i in s) and s[0]>=0 and 0<=s[1]<=s[2]
def validatom(a):
    if type(a)is not tuple or not a:return False
    k=a[0]
    if k=='Int':return len(a)==2 and type(a[1])is int and -(2**63)<=a[1]<2**63
    if k=='Bool':return len(a)==2 and type(a[1])is bool
    if k=='Bytes':return len(a)==2 and type(a[1])is bytes
    if k=='Record' and len(a)==3:
        origin,fields=a[1:]
        if not (origin==('structural',) or isinstance(origin,tuple) and len(origin)==3 and origin[0]=='checked' and type(origin[1])is int and type(origin[2])is int):return False
        return isinstance(fields,tuple) and all(isinstance(pair,tuple) and len(pair)==2 and type(pair[0])is str and validatom(pair[1]) for pair in fields) and len(set(k for k,_ in fields))==len(fields)
    return False
def validrow(row):
    f,k,v,o=row.family,row.key,row.value,row.origin
    need(f in MAP or f in DIAG,'unsupported family')
    need(type(k)is tuple and type(v)is tuple and type(o)is int,'untyped row')
    if f in DIAG:
        need(k==() and len(v)==4 and v[0] in ('error','warning') and validspan(v[1]) and v[1][0]==o and type(v[2])is str and type(v[3])is str,'bad diagnostic')
        return
    if f=='decl' and k==ARGS:
        need(o==0,'bad args source')
    else:
        need(len(k)>0 and type(k[0])is int and k[0]==o and o>0,'row source mismatch')
    if f=='decl':
        need(len(v)==6 and type(v[0])is str and validspan(v[1]) and v[1][0]==o and type(v[2])is int and v[3] in ('runtime','constant') and type(v[4])is bool and type(v[5])is bool,'bad declaration')
    elif f=='binding':
        need(len(k)==2 and len(v)==2 and all(type(x)is int for x in k+v),'bad binding')
    elif f=='assignment':
        need(len(k)==3 and all(type(x)is int for x in k) and all(type(x)is str for x in v) and tuple(sorted(set(v)))==v,'incomplete assignment shape')
    elif f=='seed':
        need(validspan(k) and v==('seed',),'active or malformed inference')
    elif f=='ctor_def':
        need(len(k)==2 and all(type(x)is int for x in k) and len(v)==2 and type(v[0])is str and v[1] in ('Int','Bool','Bytes','Str'),'bad definition')
    elif f=='instance':
        need(len(k)==3 and type(k[1])is int and type(k[2])is tuple and all(x in ('Int','Bool','Bytes','Str') for x in k[2]) and len(v)==2 and type(v[0])is str and v[1] in ('Int','Bool','Bytes','Str'),'bad instance')
    elif f=='const':need(len(k)==2 and validatom(v),'unsupported literal')
    elif f=='wire':need(len(k)==2 and all(type(x)is tuple and len(x)==2 and all(type(y)is str for y in x) for x in v),'bad wire mapping')
    elif f=='refs':
        need(len(k)==1 and all(type(x)is tuple and len(x)==3 and validspan(x[0]) and x[0][0]==o and type(x[1])is str and type(x[2])is int for x in v) and tuple(sorted(set(v)))==v,'bad reference slice')
def validate_owner(rec,ctx):
    need(rec.path in IDS and rec.role==ROLE[rec.path],'owner role mismatch')
    need(rec.context==ctx,'foreign arena/domain/options')
    need(not rec.active_local_state,'active local state')
    allowed={IDS[n] for n in closures[rec.path]}|{0}
    keys=set()
    for row in rec.rows:
        validrow(row)
        need(row.origin in allowed,'foreign source origin')
        need(row.origin!=0 or (row.family=='decl' and row.key==ARGS),'reserved source misuse')
        if row.family=='decl':
            ns=IDS[rec.path] if row.key==ARGS else row.origin
            need(row.value[2]==ns,'namespace origin mismatch')
        if row.family=='refs':
            need(all(ref[2] in (4,5,9) and ref[0][1]==ref[2] for ref in row.value),'unknown reference coordinate')
        if row.family not in DIAG:
            key=row.family,row.key
            need(key not in keys,'duplicate owner map key')
            keys.add(key)
def validate_payloads(records):
    # Separately sealed fixture identity inventory. No unknown coordinates admitted.
    declarations={row.key for rec in records for row in rec.rows if row.family=='decl' and row.key!=ARGS}
    definitions={row.key for rec in records for row in rec.rows if row.family=='ctor_def'}
    for rec in records:
        allowed={IDS[n] for n in closures[rec.path]}
        def atom(a):
            if a[0]=='Record':
                origin,fields=a[1:]
                if origin[0]=='checked':
                    need(origin[1] in allowed,'foreign checked constructor source')
                    need(origin[1:] in definitions,'unknown checked constructor identity')
                for _,v in fields:atom(v)
        for row in rec.rows:
            if row.family=='binding':
                need(row.value[0] in allowed,'foreign binding target source')
                need(row.value in declarations,'unknown binding target identity')
            elif row.family=='instance':
                need(row.key[:2] in definitions,'unknown constructor instance definition')
            elif row.family=='const':
                atom(row.value)
def make_owner(n,ctx):
    i=IDS[n];base=[
      Row('decl',ARGS,('args',(0,0,0),i,'runtime',True,False),0),
      Row('decl',(i,1),('value',span(i,1),i,'runtime',False,False),i),
      Row('decl',(i,2),('args_view',span(i,2),i,'runtime',False,True),i),
      Row('binding',(i,10),(i,1),i),Row('binding',(i,11),(i,2),i),
      Row('assignment',(i,3,4),('value',),i),
      Row('seed',span(i,3),('seed',),i),
      Row('ctor_def',(i,1),('value','Int'),i),
      Row('instance',(i,1,('Int',)),('value','Int'),i),
      Row('instance',(i,1,('Bool',)),('value','Bool'),i),
      Row('const',(i,20),('Int',i),i),
      Row('const',(i,21),('Record',('checked',i,1),(('value',('Int',i)),)),i),
      Row('const',(i,22),('Bytes',ctx.domain.encode()),i),
      Row('wire',(i,30),(('Ready','ready'),),i),
      Row('refs',(i,),((span(i,4),'value',4),(span(i,5),'args_view',5)),i),
      Row('regex',(),('error',span(i,6),'regex','synthetic-regex'),i),
      Row('regex',(),('error',span(i,6),'regex','synthetic-regex'),i),
      Row('const_diag',(),('warning',span(i,7),'const','synthetic-constant'),i),
      Row('wire_diag',(),('error',span(i,8),'wire','synthetic-wire'),i)]
    return Owner(n,ctx,ROLE[n],tuple(base))
SHARED='src/contracts/failure.xsh'; assert SHARED in IDS
parents=sorted(n for n in ORDER if SHARED in edges[n])[:2]
assert len(parents)==2
def with_dupes(records):
    by={x.path:x for x in records};source=by[SHARED];a,b=parents
    # Explicit model cross-owner shared origin witness: graph-proven dependency membership.
    # Copy representative equal map subrows; partial overlapping reference slice.
    equal=[r for r in source.rows if r.family in MAP and r.key!=ARGS and not (r.family=='refs')]
    ref=next(r for r in source.rows if r.family=='refs')
    partial=dc.replace(ref,value=tuple(sorted((ref.value[1],(span(ref.origin,9),'extra',9)))))
    duplicate_diag=next(r for r in source.rows if r.family=='regex')
    by[a]=dc.replace(by[a],rows=by[a].rows+tuple(equal)+(ref,duplicate_diag))
    by[b]=dc.replace(by[b],rows=by[b].rows+tuple(equal)+(partial,duplicate_diag))
    return tuple(by[n] for n in ORDER)
def binding_order(scope):
    deps,owner=scope[:-1],scope[-1]
    return (deps[0],owner,*deps[1:]) if deps else (owner,)
def family_order(f,scope):
    if f in ('decl','binding'):return binding_order(scope)
    if scope[-1]==root and f in ('instance','wire_diag'):return (root,)+scope[:-1]
    return scope
def canonical_map(m):return tuple(sorted(m.items(),key=lambda p:repr(p[0])))
def eager(record_map,scope,ctx,counts):
    # Direct source-like owner merge into eager per-family maps; separate views.
    maps={f:{} for f in MAP};inst_order=[];diags={f:[] for f in DIAG}
    for fam in MAP+DIAG:
        for n in family_order(fam,scope):
            for row in record_map[n].rows:
                if row.family!=fam:continue
                counts['row_visits']+=1
                k,v=row.key,row.value
                if fam in DIAG:
                    diags[fam].append(v);counts['diag_appends']+=1;continue
                m=maps[fam]
                if k not in m:
                    m[k]=v;counts['map_inserts']+=1
                    if fam=='instance':inst_order.append(k)
                elif fam=='decl' and k==ARGS:
                    existing=m[k]
                    # Namespace slot (index 2) deliberately ignored, retain first.
                    need(existing[:2]+existing[3:]==v[:2]+v[3:],'args declaration conflict')
                elif fam=='refs':
                    if m[k]!=v:m[k]=tuple(sorted(set(m[k]+v)));counts['ref_unions']+=1
                else:need(m[k]==v,f'{fam} conflict')
    return {'maps':{f:canonical_map(m) for f,m in maps.items()},'instances':tuple(inst_order),
      'diagnostics':tuple(x for f in DIAG for x in diags[f])}
class Store:
    """Index all immutable rows once; each view holds only exact owner membership + rank.
       No checked artifact, no mutable instance cache, no ownership conversion."""
    def __init__(self,records,ctx):
        self.context=ctx;self.by={};tmp=defaultdict(list);self.count=Counter()
        need(ctx.domain in ('Str','Bytes') and ctx.options==('execution','embedded_bodies'),'unsupported context options')
        for rec in records:
            validate_owner(rec,ctx)
            need(rec.path not in self.by,'duplicate owner')
            self.by[rec.path]=rec
            for i,r in enumerate(rec.rows):
                self.count['raw_owner_rows']+=1
                if r.family not in DIAG:tmp[r.family,r.key].append((rec.path,i,r.value));self.count['index_postings']+=1
        need(set(self.by)==set(ORDER),'incomplete owner inventory')
        validate_payloads(records)
        self.by=MappingProxyType(self.by)
        self.index=MappingProxyType({k:tuple(v) for k,v in tmp.items()})
        self.collisions=tuple(k for k,v in self.index.items() if len(v)>1)
        self.count['distinct_index_keys']=len(self.index)
        self.count['global_collision_groups']=len(self.collisions)
    def view(self,n,ctx):
        need(ctx==self.context,'foreign view context')
        return View(self,scopes[n])
class View:
    def __init__(self,store,scope):
        self.store=store;self.scope=scope
        self.rank={x:i for i,x in enumerate(scope)}
        self.bindrank={x:i for i,x in enumerate(binding_order(scope))}
        store.count['view_membership_refs']+=len(scope)
        store.count['view_rank_refs']+=2*len(scope)
        # Must eagerly validate *every* overlapping map identity, even unqueried.
        for f,k in store.collisions:
            store.count['collision_groups_examined']+=1
            self.resolve(f,k,mode='validation')
    def selected(self,f,k,mode='lookup'):
        rank=self.bindrank if f in ('decl','binding') else self.rank
        found=[]
        for owner,pos,value in self.store.index.get((f,k),()):
            self.store.count[mode+'_postings']+=1
            if owner in rank:
                priority=-1 if f=='instance' and self.scope[-1]==root and owner==root else rank[owner]
                found.append((priority,pos,value))
        return sorted(found,key=lambda r:(r[0],r[1]))
    def resolve(self,f,k,mode='lookup'):
        s=self.selected(f,k,mode)
        if not s:return None
        v=s[0][2]
        if f=='refs':
            arrays=[x[2] for x in s]
            return v if all(v==x for x in arrays) else tuple(sorted(set(x for a in arrays for x in a)))
        if f=='decl' and k==ARGS:
            pattern=(v[0],v[1],v[3],v[4],v[5])
            need(all((x[2][0],x[2][1],x[2][3],x[2][4],x[2][5])==pattern for x in s),'args declaration conflict')
        else:
            need(all(x[2]==v for x in s),f'{f} conflict')
        return v
    def materialize(self):
        maps={f:{} for f in MAP};inst_order=[];d=[]
        for f,k in self.store.index:
            self.store.count['reconstruction_keys_examined']+=1
            value=self.resolve(f,k,mode='reconstruction')
            if value is not None:
                maps[f][k]=value
                if f=='instance':
                    hit=self.selected(f,k,mode='reconstruction')[0];inst_order.append((hit[0],hit[1],k))
        for f in DIAG:
            owners=(root,)+self.scope[:-1] if f=='wire_diag' and self.scope[-1]==root else self.scope
            for o in owners:
                for row in self.store.by[o].rows:
                    self.store.count['reconstruction_diag_row_examinations']+=1
                    if row.family==f:d.append(row.value);self.store.count['reconstruction_diag_appends']+=1
        return {'maps':{f:canonical_map(m) for f,m in maps.items()},'instances':tuple(x[2] for x in sorted(inst_order)),'diagnostics':tuple(d)}
def strict_preflight(records,ctx):
    seen=set()
    for rec in records:
        validate_owner(rec,ctx);need(rec.path not in seen,'duplicate owner');seen.add(rec.path)
    need(seen==set(ORDER),'incomplete owner inventory')
    validate_payloads(records)
def checked_prefix(ctx):
    # Separate sequential prefix snapshots; current map.extend uses later replacement.
    eager_maps={f:{} for f in PREFIX};snapshots=[];layers=[];visited=0;prefix_checks=0
    for i,n in enumerate(ORDER):
        key=(IDS[n],1)
        layer={'signature':{(n,):('owner',ctx.domain)},'effect':{key:('fs',)},'origin':{key:('returned-param',0)}}
        if i==1:
            layer['effect'][(IDS[ORDER[0]],1)]=('io',)
            layer['origin'][(IDS[ORDER[0]],1)]=('fresh',)
        layers.append(tuple((f,tuple(m.items())) for f,m in layer.items()))
        for f,m in layer.items():
            eager_maps[f].update(m);visited+=len(m)
        expected={f:canonical_map(m) for f,m in eager_maps.items()}
        # Persistent checked prefix represented by immutable layers, lookup newest first.
        candidate={}
        for f in PREFIX:
            keys={k for l in layers for fam,rows in l if fam==f for k,v in rows}
            out={}
            for k in keys:
                for l in reversed(layers):
                    found=next((v for fam,rows in l if fam==f for kk,v in rows if kk==k),None)
                    if found is not None:out[k]=found;break
            candidate[f]=canonical_map(out)
        assert candidate==expected
        snapshots.append((tuple(layers),expected));prefix_checks+=1
    # Check first prefix retained independent of later layers.
    first,prior=snapshots[0];assert len(first)==1 and dict(prior['effect'])[(IDS[ORDER[0]],1)]==('fs',)
    assert dict(snapshots[-1][1]['effect'])[(IDS[ORDER[0]],1)]==('io',)
    assert dict(prior['origin'])[(IDS[ORDER[0]],1)]==('returned-param',0)
    assert dict(snapshots[-1][1]['origin'])[(IDS[ORDER[0]],1)]==('fresh',)
    return {'snapshots':prefix_checks,'eager_extension_rows':visited,'immutable_layer_rows':sum(len(rows) for l in layers for _,rows in l),'later_replace_control':True}
counts={};per={};saved={}
for domain in ('Str','Bytes'):
    ctx=Context('synthetic-arena-A',domain,('execution','embedded_bodies'))
    records=with_dupes(tuple(make_owner(n,ctx) for n in ORDER))
    strict_preflight(records,ctx);s=Store(records,ctx);e=Counter();actual={}
    views={n:s.view(n,ctx) for n in ORDER}
    for n in ORDER:
        reference=eager(s.by,scopes[n],ctx,e)
        got=views[n].materialize()
        assert got==reference,(domain,n)
        assert views[n].resolve('const',(999999,99)) is None
        assert views[n].resolve('const',(IDS[n],20))==dict(reference['maps']['const'])[(IDS[n],20)]
        assert views[n].resolve('decl',ARGS)==dict(reference['maps']['decl'])[ARGS]
        actual[n]=got
    # Root first-decl args namespace order differs from last-wins; diagnostics preserve duplicates.
    primary_model_counts=dict(s.count)
    full=actual[root];args_value=dict(full['maps']['decl'])[ARGS]
    assert args_value[2]==IDS[binding_order(scopes[root])[0]]
    assert args_value[2]!=IDS[binding_order(scopes[root])[-1]]
    assert len(set(full['diagnostics']))<len(full['diagnostics'])
    first_instance=full['instances'][0]
    first_wire=next(x for x in full['diagnostics'] if x[2]=='wire')
    wrong_deps_first=IDS[scopes[root][0]]
    assert first_instance[:2]==(IDS[root],1) and first_wire[1][0]==IDS[root]
    assert wrong_deps_first!=IDS[root]
    # Generic user views still start ordered dependency rows before own.
    ordinary=next(n for n in ORDER if n!=root and len(scopes[n])>1)
    ordinary_first=IDS[scopes[ordinary][0]]
    assert actual[ordinary]['instances'][0][0]==ordinary_first
    assert next(x for x in actual[ordinary]['diagnostics'] if x[2]=='wire')[1][0]==ordinary_first
    ref=dict(full['maps']['refs'])[(IDS[SHARED],)]
    assert len(ref)==3 and ref[-1][1]=='extra'
    # Changing one uniquely owned fact creates a new store, old snapshot unchanged.
    changed=list(records)
    ix=next(i for i,r in enumerate(changed) if r.path==root)
    old=changed[ix];newrows=tuple(dc.replace(r,value=('Int',-7)) if r.family=='const' and r.key==(IDS[root],20) else r for r in old.rows)
    changed[ix]=dc.replace(old,rows=newrows)
    fresh=Store(tuple(changed),ctx)
    newview=fresh.view(root,ctx);assert newview.materialize()==eager(fresh.by,scopes[root],ctx,Counter())
    assert newview.resolve('const',(IDS[root],20))==('Int',-7)
    assert views[root].resolve('const',(IDS[root],20))==('Int',IDS[root])
    assert views[root].materialize()==full
    counts[domain]={'eager':dict(e),'shared_view_model':primary_model_counts,'views':len(views),'prefix':checked_prefix(ctx),'retained_snapshot':True}
    saved[domain]=(ctx,records,s,views[root],full)
    per[domain]={'root_args_first_namespace':args_value[2],'root_diagnostics':len(full['diagnostics']),'root_unique_diagnostics':len(set(full['diagnostics'])),'shared_refs':ref,
                 'scope_units':sum(len(x) for x in scopes.values()),'entry_first_instance_source':first_instance[0],'entry_first_wire_source':first_wire[1][0],'wrong_dependency_first_source':wrong_deps_first,'generic_user_dependency_first_source':ordinary_first}
ctx,records,store,retained,full=saved['Str']
assert retained.resolve('const',(IDS[root],22))!=saved['Bytes'][3].resolve('const',(IDS[root],22))
checks=[]
def rejection(name,recs,reason,view_ctx=ctx):
    def rr(candidate):
        try:
            if candidate:
                st=Store(recs,ctx);st.view(root,view_ctx) # no materialization/lookup
            else:
                strict_preflight(recs,ctx);need(view_ctx==ctx,'foreign view context')
                eager({r.path:r for r in recs},scopes[root],ctx,Counter())
        except Refused as err:
            assert reason in str(err),(name,reason,str(err));return str(err)
        raise AssertionError((name,'did not refuse',candidate))
    reasons=(rr(False),rr(True));checks.append({'case':name,'reference':reasons[0],'candidate':reasons[1]})
    # Previously published snapshot remains exactly intact after failed creation.
    assert retained.materialize()==full
def mutate_owner(n,fn):
    return tuple(fn(x) if x.path==n else x for x in records)
def mutate_row(n,f,k,change):
    return mutate_owner(n,lambda r: dc.replace(r,rows=tuple(change(x) if x.family==f and x.key==k else x for x in r.rows)))
n=parents[0];i=IDS[SHARED]
# Counterexample suite tests equal duplicates already in both contexts, then differing typed conflicts.
for idx,v,name in [(0,'not_args','name'),(1,(0,1,2),'span'),(3,'constant','kind'),(4,False,'global'),(5,True,'exported')]:
    rejection('args-'+name,mutate_row(n,'decl',ARGS,lambda x,idx=idx,v=v:dc.replace(x,value=x.value[:idx]+(v,)+x.value[idx+1:])), 'args declaration conflict')
rejection('ordinary-decl',mutate_row(n,'decl',(i,1),lambda x:dc.replace(x,value=('wrong',)+x.value[1:])), 'decl conflict')
rejection('binding',mutate_row(n,'binding',(i,10),lambda x:dc.replace(x,value=(i,2))), 'binding conflict')
rejection('assignment-complete',mutate_row(n,'assignment',(i,3,4),lambda x:dc.replace(x,value=('other',))), 'assignment conflict')
rejection('ctor-instance',mutate_row(n,'instance',(i,1,('Int',)),lambda x:dc.replace(x,value=('value','Bool'))), 'instance conflict')
rejection('ctor-definition',mutate_row(n,'ctor_def',(i,1),lambda x:dc.replace(x,value=('other','Int'))), 'ctor_def conflict')
rejection('constant-int-bool',mutate_row(n,'const',(i,20),lambda x:dc.replace(x,value=('Bool',True))), 'const conflict')
rejection('checked-structural-origin',mutate_row(n,'const',(i,21),lambda x:dc.replace(x,value=('Record',('structural',),x.value[2]))), 'const conflict')
rejection('wire',mutate_row(n,'wire',(i,30),lambda x:dc.replace(x,value=(('Ready','wrong'),))), 'wire conflict')
rejection('foreign-arena',mutate_owner(n,lambda x:dc.replace(x,context=dc.replace(ctx,arena='foreign'))),'foreign arena/domain/options')
rejection('foreign-domain',mutate_owner(n,lambda x:dc.replace(x,context=dc.replace(ctx,domain='Bytes'))),'foreign arena/domain/options')
rejection('foreign-view',records,'foreign view context',dc.replace(ctx,domain='Bytes'))
rejection('foreign-options',mutate_owner(n,lambda x:dc.replace(x,context=dc.replace(ctx,options=('interactive',)))),'foreign arena/domain/options')
rejection('wrong-role',mutate_owner(n,lambda x:dc.replace(x,role='entry')),'owner role mismatch')
rejection('active-local',mutate_owner(n,lambda x:dc.replace(x,active_local_state=True)),'active local state')
rejection('unsupported-family',mutate_owner(n,lambda x:dc.replace(x,rows=x.rows+(Row('cli_cache',(IDS[n],40),('dynamic',),IDS[n]),))),'unsupported family')
rejection('unsupported-literal',mutate_row(n,'const',(i,20),lambda x:dc.replace(x,value=('Regex','x'))),'unsupported literal')
rejection('foreign-source',mutate_owner(n,lambda x:dc.replace(x,rows=x.rows+(Row('const',(99999,40),('Int',0),99999),))),'foreign source origin')
rejection('malformed-row-source',mutate_row(n,'const',(i,20),lambda x:dc.replace(x,origin=99999)),'row source mismatch')
rejection('duplicate-owner-key',mutate_owner(n,lambda x:dc.replace(x,rows=x.rows+(x.rows[1],))),'duplicate owner map key')
rejection('missing-owner',tuple(x for x in records if x.path!=n),'incomplete owner inventory')
# Nested-reference seal, new preregistered hostile cases.
rejection('foreign-binding-target',mutate_row(n,'binding',(i,10),lambda x:dc.replace(x,value=(99999,2))),'foreign binding target source')
rejection('unknown-binding-target',mutate_row(n,'binding',(i,10),lambda x:dc.replace(x,value=(i,99999))),'unknown binding target identity')
rejection('foreign-checked-ctor',mutate_row(n,'const',(i,21),lambda x:dc.replace(x,value=('Record',('checked',99999,1),x.value[2]))),'foreign checked constructor source')
rejection('unknown-checked-ctor',mutate_row(n,'const',(i,21),lambda x:dc.replace(x,value=('Record',('checked',i,99999),x.value[2]))),'unknown checked constructor identity')
rejection('unknown-instance-definition',mutate_row(n,'instance',(i,1,('Int',)),lambda x:dc.replace(x,key=(i,99999,('Int',)))),'unknown constructor instance definition')
rejection('reserved-source-diag',mutate_owner(n,lambda x:dc.replace(x,rows=x.rows+(Row('regex',(),('error',(0,1,2),'r','x'),0),))),'reserved source misuse')
rejection('foreign-namespace',mutate_row(n,'decl',(i,1),lambda x:dc.replace(x,value=x.value[:2]+(99999,)+x.value[3:])), 'namespace origin mismatch')
rejection('unknown-reference-coordinate',mutate_row(n,'refs',(i,),lambda x:dc.replace(x,value=x.value+((span(i,99),'unknown',99),))),'unknown reference coordinate')
# Adding a duplicate import edge cannot introduce duplicate owner contributions.
dup=dict(edges);dup[n]=edges[n]+(edges[n][0],)
assert order(dup)==ORDER and all(closure(x,dup)==closures[x] for x in ORDER)
# Explicit weakened mutants: wrong args precedence, dedup diag, concatenated refs, first-wins conflict/prefix.
assert dict(full['maps']['decl'])[ARGS][2]!=IDS[binding_order(scopes[root])[-1]]
assert len(full['diagnostics'])!=len(set(full['diagnostics']))
source=next(x for x in records if x.path==SHARED)
baseline_ref=next(r.value for r in source.rows if r.family=='refs')
assert len(baseline_ref)*2+2!=len(dict(full['maps']['refs'])[(i,)])
report={'graph':{'nodes':len(edges),'edges':544,'closure_incidence':1190},'contexts':counts,'controls':per,'rejections':checks,'duplicate_import_dedup':True,
        'mutants':{'last_args_namespace_rejected':True,'diagnostic_dedup_rejected':True,'ref_concat_rejected':True,'unchecked_first_wins_conflicts_rejected':True,'prefix_first_wins_rejected':True,'entry_deps_first_rejected':True}}
def encoder(x):
    if isinstance(x,bytes):return {'bytes_hex':x.hex()}
    raise TypeError(type(x))
(W/'result-entry-order.json').write_text(json.dumps(report,default=encoder,sort_keys=True,indent=2)+'\n')
print(json.dumps(report,default=encoder,sort_keys=True,indent=2))
