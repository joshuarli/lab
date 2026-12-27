from pathlib import Path
import bisect,collections,hashlib,itertools,json,re,subprocess,sys
root=Path(sys.argv[1])
f=root/'frozen'; e=root/'evidence'
source=(f/'tr-source.xsh').read_text()
closure=(f/'tr-closure.xsh').read_text()
# Independently establish exact source slices, including source ordering.
decls=['type Count','type Run','const ZERO']
fns=['compare','add','subtract','total','contains','value_at']
raw=source.splitlines(keepends=True)
blocks=[]
for d in decls:
    matches=[l for l in raw if l.startswith(d+' = ')]
    assert len(matches)==1,d
    blocks.append(matches[0])
for n in fns:
    start,=[i for i,l in enumerate(raw) if l.startswith('pure '+n+'(')]
    stop=next(i for i in range(start+1,len(raw)) if raw[i]=='}\n')
    blocks.append(''.join(raw[start:stop+1]))
expected_closure=''.join(blocks[:3])+'\n'.join(blocks[3:])
assert closure==expected_closure
assert len(closure.encode())==1088 and len(closure.splitlines())==37
family=json.loads((f/'family.json').read_text()); features=json.loads((f/'features.json').read_text())
assert len(family)==69 and len(features)==26
base=10**9
def scalar(major,minor):
    major,minor=int(major),int(minor)
    assert major>=0 and 0<=minor<base
    return major*base+minor
def count_value(n): return dict(zip(('major','minor'),divmod(n,base)))
def typed(x,y):
    if type(x) is not type(y):return False
    if type(x) is dict:return x.keys()==y.keys() and all(typed(x[k],y[k]) for k in x)
    if type(x) is list:return len(x)==len(y) and all(typed(a,b) for a,b in zip(x,y))
    return x==y
C=r'\{major: (\d+), minor: (\d+)\}'
R=r'\{byte: (\d+), count: '+C+r', character_class: ("[^"]*")\}'
computed={}
for item in family:
    id=item['id']
    assert item['source'].startswith(closure+'\npure main()')
    expr=item['source'][len(closure):].splitlines()[2].strip()
    if id.startswith(('compare','add','subtract')):
        m=re.fullmatch(r'(compare|add|subtract)\('+C+r', '+C+r'\)(?: == (\d+))?',expr)
        name,a,b,c,d,target=m.groups(); a=scalar(a,b); b=scalar(c,d)
        result=(a>b)-(a<b) if name=='compare' else count_value(a+b if name=='add' else a-b)
        if target is not None: result=result==int(target)
    else:
        m=re.fullmatch(r'(total|contains|value_at)\((\[.*\])(?:, (.*))?\)(.*)',expr)
        name,rows,arg,post=m.groups()
        runs=[(int(v),scalar(a,b)) for v,a,b,_ in re.findall(R,rows)]
        # Confirm whole list consists of parsed record literals; count each
        # opening byte key, no unparsed record can silently disappear.
        assert rows.count('{byte: ')==len(runs)
        if name=='total': result=count_value(sum(n for _,n in runs))
        elif name=='contains': result=int(arg) in {v for v,_ in runs}
        else:
            a,b=re.fullmatch(C,arg).groups(); position=scalar(a,b)
            ends=list(itertools.accumulate(n for _,n in runs))
            result=runs[min(bisect.bisect_right(ends,position),len(runs)-1)][0]
        if post:
            if post.startswith('.minor'): result=result['minor'];post=post[len('.minor'):]
            target,=re.fullmatch(r' == (\d+)',post).groups()
            result=result==int(target)
    assert typed(result,item['expected']),(id,result,item['expected'])
    computed[id]=result
assert sum(x is False for x in computed.values())>=4
print('69 family wrappers preserve closure; independent arbitrary-int / cumulative prefix (bisect) expected exact')
feature_expected={'leaf-count':3,'nested-field':7,'nested-pass-chain':4,'list-record-parameter':4,'list-record-empty':0,'record-constant':0,'constant-ordinary':3,'record-equality':True,'record-inequality':False,'int-if-expression':1,'int-if-expression-false':2,'typed-tail-if-else-if':0,'list-iteration':6,'list-negative-index':3,'record-list-iteration':7,'record-list-negative-index':4}
assert set(feature_expected)=={x['id'] for x in features if x['oracle']=='success'}
for item in features:
 if item['oracle']=='success':assert typed(feature_expected[item['id']],item['expected'])
success=refuse=observe=runtime=0
for group,items,calc in [('family',family,computed),('features',features,feature_expected)]:
 rows=[json.loads(s) for s in (e/(group+'-reference.jsonl')).read_text().splitlines()]
 indexed={x['id']:x for x in items}
 assert len(rows)==2*len(items) and len({(r['id'],r['route']) for r in rows})==len(rows)
 for row in rows:
    item=indexed[row['id']]
    assert row['route'] in ('default','forced') and row['oracle']==item['oracle']
    if row['oracle']=='success':
      assert row['check_rc']==row['rc']==0 and not row['stderr'] and not row['check_stdout']
      result=json.loads(row['stdout'])
      assert typed(result,calc[row['id']]) and typed(row['expected'],result)
      success+=1
    elif row['oracle']=='refuse':
      assert row['check_rc']==2 and 'rc' not in row and 'err[check.' in row['check_stderr'];refuse+=1
    elif row['oracle']=='checker-observe':
      assert row['check_rc']==0 and 'rc' not in row;observe+=1
    else:
      assert row['check_rc']==0 and row['rc']==3 and not row['stdout']
      assert 'index-out-of-range' in row['stderr'];runtime+=1
 for mode in ('default','forced'):
    model=[json.loads(s) for s in (e/(group+'-model-'+mode+'.jsonl')).read_text().splitlines()]
    assert len(model)==len(items) and [r['id'] for r in model]==[x['id'] for x in items]
    for r in model: assert r['admitted'] is False and r['checked'] is False and r['count']==0 and r['reason'] and r['result']==''
    assert not (e/(group+'-model-'+mode+'.stderr')).read_bytes()
 assert (e/(group+'-model-default.jsonl')).read_bytes()==(e/(group+'-model-forced.jsonl')).read_bytes()
print('actual typed product success',success,'checker refusal',refuse,'checker observation',observe,'runtime index fault',runtime)
print('model 95 × 2 refusals, empty functions, byte identical routes, no stdout execution')
