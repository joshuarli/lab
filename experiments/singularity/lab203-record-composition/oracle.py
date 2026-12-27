#!/usr/bin/env python3
"""Independent finite domains and authored expected Buildlib row shapes.
Does not derive expected results by calling candidate shape/eval functions.
Candidate imported only as subject under test; generated values/types come
from explicitly finite atoms and set-level truth conditions.
"""
import itertools,json,collections
from pathlib import Path
import model as m

ROOT=Path(__file__).resolve().parent
LABELS=('a','b','c');STATES=('absent','Int','Str','Bool','Null')

def make_case(states,side):
    # Independent enumeration from declared primitive domain, not inference.
    vals={};types={}
    for i,(name,kind) in enumerate(zip(LABELS,states)):
        if kind=='absent':continue
        types[name]=kind
        vals[name]={'Int':(100+i) if side=='left' else (-100-i),
                    'Str':side+'-'+name,'Bool':side=='left','Null':None}[kind]
    return vals,types

def same(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,dict):return set(a)==set(b) and all(same(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b

def expected_row(fields):return {'exact':True,'fields':fields}
def require(x,y):assert same(x,y),(x,y)

def expect_refuse(fn,code):
    try:fn()
    except m.Refusal as e:assert e.code==code,(e.code,code)
    else:raise AssertionError('unexpected acceptance: '+code)

def run():
    functions,schemes=m.load();c=schemes['compose'];f=schemes['forward']
    result=('union',('var',0),('var',1));constraints=(('exact',('var',0)),('exact',('var',1)),('disjoint',('var',0),('var',1)))
    assert c.parameters==('left','right') and c.result==result and c.constraints==constraints
    assert f.parameters==('first','second') and f.result==result and f.constraints==constraints
    assert schemes['attach'].result==result and schemes['attach'].constraints==constraints
    assert schemes['known_order'].result[0]=='ordered' and not schemes['known_order'].constraints
    counts=collections.Counter();mutants=collections.Counter();rows=list(itertools.product(STATES,repeat=len(LABELS)))
    for ls,rs in itertools.product(rows,rows):
        left,lt=make_case(ls,'left');right,rt=make_case(rs,'right');intersection=set(lt)&set(rt)
        # independent set predicate: all actual labels disjoint; future exact
        # field types are their declared source-side types, not model outputs.
        accepted=not intersection
        for name in ('compose','forward'):
            counts[name+'_total']+=1
            if accepted:
                ty,value=m.checked_call(functions,schemes,name,[left,right]);require(m.serialize(ty),expected_row(dict(lt,**rt)));require(value,dict(left,**right));counts[name+'_accepted']+=1
            else:
                expect_refuse(lambda:m.checked_call(functions,schemes,name,[left,right]),'row-overlap');counts[name+'_refused']+=1
        # Known closed ordered spread is *not* disjoint union. Right wins
        # even a collision of equal type; null is present and a valid writer.
        actual=m.ordered_shape([('spread',None,m.type_of(left)),('spread',None,m.type_of(right))]);require(m.serialize(actual),expected_row(dict(lt,**rt)))
        out=m.execute_spread_effects([('spread',None,'left',left,None),('spread',None,'right',right,None)]);require(out,{'trace':['left','right'],'error':None,'result':dict(left,**right)});counts['ordered_total']+=1
        if intersection:counts['ordered_overlap']+=1
        # Deliberate wrong alternatives, counted only when the independent
        # expected result would catch them, not considered real compiler mutants.
        if accepted:
            correct=expected_row(dict(lt,**rt))
            wrong_collapse=correct if lt==rt else 'row-overlap'
            if not same(wrong_collapse,correct):mutants['collapsed-row-variable']+=1
            wrong_right_only=expected_row(dict(rt))
            if not same(wrong_right_only,correct):mutants['right-only-drops-row']+=1
            wrong_erasure=expected_row({k:'Any' for k in dict(lt,**rt)})
            if not same(wrong_erasure,correct):mutants['erase-types-to-any']+=1
        wrong_first=dict(right,**left)
        if intersection and not same(wrong_first,dict(left,**right)):mutants['first-writer']+=1
        if intersection and (any(lt[k]=='Null' or rt[k]=='Null' for k in intersection)):
            left_without={k for k,v in lt.items() if v!='Null'};right_without={k for k,v in rt.items() if v!='Null'}
            if not (left_without&right_without):mutants['null-is-absence']+=1
    assert counts=={'compose_total':15625,'compose_accepted':729,'compose_refused':14896,'forward_total':15625,'forward_accepted':729,'forward_refused':14896,'ordered_total':15625,'ordered_overlap':14896},counts

    # Explicit existing behavior and lower-bound witnesses. Width/branch
    # evidence is generated from concrete actual values, then loses exactness.
    hidden={'name':'n','x':'hidden'};wide=m.type_of(hidden);visible=m.width(wide,{'name':'Str'})
    seed={'x':1}
    expect_refuse(lambda:m.checked_call(functions,schemes,'compose',[seed,hidden],[m.type_of(seed),visible]),'exact-row-unproved')
    expect_refuse(lambda:m.ordered_shape([('spread',None,m.type_of(seed)),('spread',None,visible)]),'spread-hides-field')
    wrong_visibility=m.disjoint_shape(m.type_of(seed),m.row(visible.mapping()))
    assert wrong_visibility.exact and wrong_visibility.get('x')=='Int' and hidden['x']!='Int'
    mutants['lower-bound-missing-is-absent']+=1
    # Explicit named overwrite after leading spread is an incumbent operation.
    ty,val=m.checked_call(functions,schemes,'one_leading',[hidden],[visible]);require(m.serialize(ty),{'exact':False,'fields':{'name':'Str','state':'Str'}});require(val,{'name':'n','x':'hidden','state':'staged-only'})
    # Width can hide fields even when actual happen to be disjoint. Never
    # interpret a static lower bound as guarantee from favorable sample.
    expect_refuse(lambda:m.checked_call(functions,schemes,'compose',[{'z':1},hidden],[m.type_of({'z':1}),visible]),'exact-row-unproved')
    branch=m.branch_join(m.type_of({'name':'n'}),wide);assert not branch.exact
    expect_refuse(lambda:m.checked_call(functions,schemes,'forward',[seed,hidden],[m.type_of(seed),branch]),'exact-row-unproved')
    samebranch=m.branch_join(m.type_of({'name':'one'}),m.type_of({'name':'two'}));ty,val=m.checked_call(functions,schemes,'forward',[seed,{'name':'one'}],[m.type_of(seed),samebranch]);require(m.serialize(ty),expected_row({'name':'Str','x':'Int'}));require(val,{'name':'one','x':1})
    expect_refuse(lambda:m.checked_call(functions,schemes,'compose',[seed,hidden],[m.type_of(seed),m.row({'name':'Str'})]),'invalid-fact')
    expect_refuse(lambda:m.checked_call(functions,schemes,'compose',[{'a':1},True]),'not-record')
    expect_refuse(lambda:m.checked_call(functions,schemes,'compose',[{'a':1},{'a':1}]),'row-overlap')
    expect_refuse(lambda:m.checked_call(functions,schemes,'stage_observer',[{'source_revision':'r'}]),'unknown-field')
    ty,val=m.checked_call(functions,schemes,'known_order',[]);require(m.serialize(ty),expected_row({'a':'Str','b':'Str','c':'Bool'}));require(val,{'a':'after','b':'before','c':True})
    ty,val=m.checked_call(functions,schemes,'known_disjoint',[]);require(m.serialize(ty),expected_row({'a':'Int','b':'Int'}));require(val,{'a':1,'b':2})
    counts['boundary_controls']=12

    # Actual Buildlib fixtures have these heterogeneous extra fields. We keep
    # Json List[Any] opaque rather than grant unchecked heterogeneous access.
    rev='0123456789abcdef0123456789abcdef01234567';lock='0c030586945fe504b604ecc2e875c38ede400cd5cd73da9730302162e6b02c6f'
    base={'schema_version':1,'product':'cpython','version':'3.15.1','target':'aarch64-apple-darwin','source_revision':rev,'sources_lock_sha256':lock}
    bty={'schema_version':'Int','product':'Str','version':'Str','target':'Str','source_revision':'Str','sources_lock_sha256':'Str'}
    arg=[base[k] for k in ('product','version','target','source_revision','sources_lock_sha256')]
    extra_rows=[
      ({},{}),
      ({'toolchain':{'zeta':1,'alpha':[{'b':1,'a':2}]},'hardening':True,'archive':{'size':5}},
       {'toolchain':expected_row({'zeta':'Int','alpha':['List',expected_row({'a':'Int','b':'Int'})]}),'hardening':'Bool','archive':expected_row({'size':'Int'})}),
      ({'x':{'b':1,'a':2},'y':3},{'x':expected_row({'a':'Int','b':'Int'}),'y':'Int'}),
      ({'a':None,'z':['café',{'ratio':-0.000012,'b':2,'a':1}]},{'a':'Null','z':['List','Any']})]
    for extra,etype in extra_rows:
        t,r=m.checked_call(functions,schemes,'manifest',arg+[extra]);require(m.serialize(t),expected_row(dict(bty,**etype)));require(r,dict(base,**extra));counts['manifest_actual_shapes']+=1
    for extra in ({'product':'other'},{'schema_version':2},{'source_revision':None}):
        expect_refuse(lambda:m.checked_call(functions,schemes,'manifest',arg+[extra]),'row-overlap');counts['manifest_clash']+=1
    # Source and artifact row types independently inferred from parameters.
    # These are symbolic placeholder receipt inputs only, not qualification.
    for revision,size,sha,lock_sha in [(rev,10,'a'*64,'b'*64),('f'*40,0,'c'*64,'d'*64)]:
        tag='release-'+revision;url='https://example.invalid/'+tag+'/buildlib-xsh.zip'
        t,r=m.checked_call(functions,schemes,'stage_row',[revision,tag,url,size,sha,lock_sha]);expected={'source_revision':revision,'release_tag':tag,'archive_url':url,'state':'staged-only','archive_bytes':size,'archive_sha256':sha,'library_lock_sha256':lock_sha}
        stype={'source_revision':'Str','release_tag':'Str','archive_url':'Str','state':'Str','archive_bytes':'Int','archive_sha256':'Str','library_lock_sha256':'Str'}
        require(m.serialize(t),expected_row(stype));require(r,expected)
        t,obs=m.checked_call(functions,schemes,'stage_observer',[r]);require(m.serialize(t),expected_row({'revision':'Str','size':'Int','checksum':'Str','state':'Str'}));require(obs,{'revision':revision,'size':size,'checksum':sha,'state':'staged-only'})
        counts['stage_placeholder_shape']+=1
        # Qualification row is only a structural combination, never authority.
        qt,q=m.checked_call(functions,schemes,'qualify_row',[revision,sha,lock_sha]);require(m.serialize(qt),expected_row({'qualified_revision':'Str','qualified_archive_sha256':'Str','qualified_lock_sha256':'Str','qualified':'Bool'}))
        at,combined=m.checked_call(functions,schemes,'attach',[r,q]);require(combined,dict(expected,qualified_revision=revision,qualified_archive_sha256=sha,qualified_lock_sha256=lock_sha,qualified=True));require(m.serialize(at),expected_row(stype|{'qualified_revision':'Str','qualified_archive_sha256':'Str','qualified_lock_sha256':'Str','qualified':'Bool'}));counts['stage_placeholder_attach']+=1

    # Exact ordered value effect/failure traces are handwritten independent
    # expectations. No candidate-derived oracle and no real effects.
    effects=[
      ([('field','a','first',1,None),('spread',None,'later',{'a':'after'},None)],{'trace':['first','later'],'error':None,'result':{'a':'after'}}),
      ([('spread',None,'right',{'a':False},None),('field','a','left',None,None)],{'trace':['right','left'],'error':None,'result':{'a':None}}),
      ([('field','a','first',None,'early'),('spread',None,'later',{'a':2},None)],{'trace':['first'],'error':'early','result':None}),
      ([('field','a','first',1,None),('spread',None,'later',None,'late'),('field','a','never',2,None)],{'trace':['first','later'],'error':'late','result':None})]
    for items,want in effects:require(m.execute_spread_effects(items),want);counts['effect_controls']+=1
    wrong_sort=m.execute_spread_effects(sorted(effects[1][0],key=lambda x:x[2]))
    if not same(wrong_sort,effects[1][1]):mutants['sort-effects']+=1
    wrong_skip=m.execute_spread_effects(effects[0][0][1:])
    if not same(wrong_skip,effects[0][1]):mutants['skip-overwritten-evaluation']+=1
    wrong_partial={'trace':['first','later'],'error':'late','result':{'a':1}}
    if not same(wrong_partial,effects[3][1]):mutants['publish-partial-failure']+=1
    assert all(n>0 for n in mutants.values()) and len(mutants)==9,mutants
    return {'counts':dict(counts),'oracle_mutation_detections':dict(mutants),'schemes':{k:{'parameters':v.parameters,'result':m.serialize(v.result),'constraints':m.serialize(v.constraints)} for k,v in schemes.items()},'scope':'finite detached model; no product feature, no provenance claim'}

if __name__=='__main__':
    out=run();print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
