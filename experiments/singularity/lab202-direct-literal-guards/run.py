#!/usr/bin/env python3
"""Frozen LAB202 source-local gate. Only owned source and check-only IR fixtures."""
import csv,gzip,hashlib,json,os,pathlib as p,resource,re,subprocess as sp,sys,time,collections
ROOT=p.Path(__file__).resolve().parent
BINARY=ROOT.parent/'xsh-release4201fdd5-shared'
AWAY=('fleet-bytes-cases','projection-data32','schema143-source35')
ENV={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
sha=lambda b:hashlib.sha256(b).hexdigest()
EXPECTED_CAND='7a8fcd1eb51fd99e62183e83903c56a9c016ea3121d8e4cb5cb081075278a68d'
BASE='bd4ed552d91eed4b369fea0c1fc1927416461f9f58d143b3ca8620efa0a9b770'
def limit():resource.setrlimit(resource.RLIMIT_AS,(1536*1024**2,1536*1024**2))
def guard():
    mem=int(next(x.split()[1] for x in p.Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
    assert mem>=1536*1024,('insufficient memory',mem)
    assert sum(x.stat().st_size for x in ROOT.rglob('*') if x.is_file())<250*1024**2,'disk budget'
def exec_one(name,cwd,argv,route='default'):
    guard();env=dict(ENV)
    if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    q=sp.run(['nice','-n','10',*map(str,argv)],cwd=cwd,env=env,capture_output=True,timeout=180,preexec_fn=limit)
    (ROOT/'evidence'/f'{name}.stdout.gz').write_bytes(gzip.compress(q.stdout,mtime=0))
    (ROOT/'evidence'/f'{name}.stderr').write_bytes(q.stderr)
    (ROOT/'evidence'/f'{name}.exit').write_text(str(q.returncode)+'\n')
    print(name,q.returncode,len(q.stdout),sha(q.stdout),flush=True)
    assert q.returncode==0,(name,q.returncode,q.stderr)
    if argv[0]==BINARY/'xsht' and argv[1]=='check':assert not q.stdout and re.fullmatch(rb'xsht check: [^\n]+\n',q.stderr),(name,q.stdout,q.stderr)
    else:assert not q.stderr,(name,q.stderr)
    return q.stdout
def same_type(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,dict):return set(a)==set(b) and all(same_type(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(same_type(x,y) for x,y in zip(a,b))
    return a==b
def exact_expected(out,name):
    expected=gzip.decompress((ROOT/'expected'/f'{name}.stdout.gz').read_bytes());assert out==expected,(name,sha(out),sha(expected))
def fixture(n):return ROOT/'frozen'/f'{n}.json'
def run(name,mode,script,args=(),route='default'):
    return exec_one(name,ROOT/mode,[BINARY/'xsh',script,'--',*args],route)
def check(mode,script):return exec_one(f'{mode}-check-{script}',ROOT/mode,[BINARY/'xsht','check','--format','json',script])
def verify():
    assert sha((BINARY/'xsh').read_bytes())=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
    assert sha((BINARY/'xsht').read_bytes())=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
    assert sha((ROOT/'baseline/lexer.xsh').read_bytes())==BASE and sha((ROOT/'candidate/lexer.xsh').read_bytes())==EXPECTED_CAND
    for ln in (ROOT/'INPUTS.sha256').read_text().splitlines():
        h,name=ln.split('  ',1);assert sha((ROOT/name).read_bytes())==h,name
    b=(ROOT/'baseline/lexer.xsh').read_bytes();c=(ROOT/'candidate/lexer.xsh').read_bytes()
    for prefix,byte in [('b',98),('p',112),('g',103)]:
        a=f'if numeric.prefix_at(source, at, "{prefix}\\\"") {{'.encode();g=f'if b == {byte} and numeric.prefix_at(source, at, "{prefix}\\\"") {{'.encode();assert b.count(a)==1;b=b.replace(a,g)
    assert b==c
    assert {n.name for n in (ROOT/'baseline').glob('*.xsh')}=={n.name for n in (ROOT/'candidate').glob('*.xsh')}
    for n in (ROOT/'baseline').glob('*.xsh'):
        if n.name!='lexer.xsh':assert n.read_bytes()==(ROOT/'candidate'/n.name).read_bytes(),n.name
    for ln in (ROOT/'frozen/combined-source-manifest.tsv').read_text().splitlines():
        n,blob,h=ln.split('\t');path=ROOT/'baseline'/n;assert sha(path.read_bytes())==h and sp.check_output(['git','hash-object',path],text=True).strip()==blob
    for mode,probe in [('baseline','probe-base'),('candidate','probe-candidate')]:
        assert (ROOT/probe/'lexer.xsh').read_bytes()==(ROOT/mode/'lexer.xsh').read_bytes()+(ROOT/'frozen/fixed-probe-tail.xsh').read_bytes()
        assert (ROOT/probe/'numeric.xsh').read_bytes()==(ROOT/mode/'numeric.xsh').read_bytes()
    old=json.loads((ROOT/'historical/schema135-090.json').read_bytes());new=json.loads(fixture('schema135-090.superseding').read_bytes());diff=[(a,b) for a,b in zip(old,new) if a!=b];assert len(old)==len(new)==30 and len(diff)==1 and diff[0][0]['id']=='scope-nested-type' and diff[0][1]==dict(diff[0][0],oracle='success')
def semantic():
    for mode in ('baseline','candidate'):
        for s in ('lexer.xsh','pipeline.xsh','lex_compare.xsh','prefix_compare.xsh','measure.xsh','fuel_compare.xsh','interrupt_runner.xsh'): check(mode,s)
    for mode in ('probe-base','probe-candidate'):check(mode,'fixed_compare.xsh')
    lex=json.loads(fixture('direct-lex').read_bytes());pref=json.loads(fixture('direct-prefix').read_bytes());fixed=json.loads(fixture('fixed-actual').read_bytes())
    for route in ('default','forced'):
        for mode in ('baseline','candidate'):
            v=run(f'direct-lex.{mode}.{route}',mode,'lex_compare.xsh',(fixture('direct-lex'),),route)
            got=list(map(json.loads,v.splitlines()));assert len(got)==len(lex)
            for a,b in zip(got,lex):assert same_type(a,{'id':b['id'],'lexed':b['want']}),(mode,route,b['id'],a,b['want'])
            v=run(f'direct-prefix.{mode}.{route}',mode,'prefix_compare.xsh',(fixture('direct-prefix'),),route)
            got=list(map(json.loads,v.splitlines()));assert len(got)==len(pref)
            for a,b in zip(got,pref):assert same_type(a,{'id':b['id'],'actual':b['want']}),(mode,route,b['id'],a,b['want'])
            for n,s in [('lexical-controls','lex_compare.xsh'),('independent-lex','lex_compare.xsh'),('prefix-actual','prefix_compare.xsh')]:
                exact_expected(run(f'{n}.{mode}.{route}',mode,s,(fixture(n),),route),f'{n}.{route}.composition')
        for mode in ('probe-base','probe-candidate'):
            v=run(f'fixed.{mode}.{route}',mode,'fixed_compare.xsh',(fixture('fixed-actual'),),route);exact_expected(v,f'lab201-fixed.{route}')
            got=list(map(json.loads,v.splitlines()));assert len(got)==len(fixed)
            for a,b in zip(got,fixed):assert same_type(a,{'id':b['id'],'actual':b['want']}),(mode,route,b['id'])
def profile_row(profile,mode):
    assert profile['complete'] and profile['execution_status']==0 and profile['completeness']['dropped']==profile['completeness']['omitted_path_calls']==0
    s=profile['sites'];edges=profile['edges'];src=(ROOT/mode/'lexer.xsh').read_bytes();direct={}
    for i,x in enumerate(s):
        cs=x['call_site_span']
        if x['name']!='prefix_at' or x['file']!='numeric.xsh' or not cs or cs['file']!='lexer.xsh':continue
        ex=src[cs['start']:cs['end']].decode()
        for tag in ('b','p','g'):
            if ex==f'numeric.prefix_at(source, at, "{tag}\\\"")':
                assert tag not in direct
                direct[tag]={'site':i,'calls':x['calls'],'bytes':x['alloc_bytes'],'events':x['alloc_count'],'expr':ex,'span':cs}
    adj=collections.defaultdict(set)
    for e in edges:adj[e['caller']].add(e['callee'])
    ids={x['site'] for x in direct.values()}
    for i in ids:
        todo=list(adj[i]);seen=set()
        while todo:
            j=todo.pop();assert j not in ids
            if j not in seen:seen.add(j);todo.extend(adj[j])
        incoming=[e for e in edges if e['callee']==i];assert incoming and sum(e['calls'] for e in incoming)==s[i]['calls'] and all(s[e['caller']]['name']=='lex_flat' for e in incoming)
    if mode=='baseline':assert set(direct)=={'b','p','g'}
    for tag in ('b','p','g'):direct.setdefault(tag,{'calls':0,'bytes':0,'events':0})
    roots=set(range(len(s)))-{e['callee'] for e in edges}
    return dict(sites=direct,total_calls=sum(x['calls'] for x in direct.values()),total_bytes=sum(x['bytes'] for x in direct.values()),profile_root_bytes=sum(s[i]['alloc_bytes'] for i in roots))
def economics():
    rows=[]
    for case in AWAY:
        obs=[];expected=None
        for label,mode in [('A1','baseline'),('B1','candidate'),('B2','candidate'),('A2','baseline')]:
            stats=ROOT/'evidence'/f'{case}.{label}.stats.json';prof=ROOT/'evidence'/f'{case}.{label}.profile.json'
            out=exec_one(f'{case}.{label}.stats',ROOT/mode,[BINARY/'xsht','runtime-stats','--json',stats,ROOT/mode/'measure.xsh','--',fixture(case),'whole'])
            if expected is None:expected=out
            assert out==expected
            d=json.loads(stats.read_bytes());assert d['status']==0 and d['tracking_active']
            profout=exec_one(f'{case}.{label}.profile',ROOT/mode,[BINARY/'xsht','profile','--json',prof,'--quiet','measure.xsh','--',fixture(case),'whole']);assert out==profout
            obs.append(dict(label=label,execution=d['execution'],profile=profile_row(json.loads(prof.read_bytes()),mode)))
        a=[x['execution'] for x in obs if x['label'][0]=='A'];b=[x['execution'] for x in obs if x['label'][0]=='B']
        reduction=100*(1-max(x['alloc_bytes'] for x in b)/min(x['alloc_bytes'] for x in a));peak=100*(max(x['peak_bytes'] for x in b)/min(x['peak_bytes'] for x in a)-1);aa=100*abs(a[0]['alloc_bytes']-a[1]['alloc_bytes'])/min(x['alloc_bytes'] for x in a)
        ac=[x['profile'] for x in obs if x['label'][0]=='A'];bc=[x['profile'] for x in obs if x['label'][0]=='B'];assert [(x['total_calls'],x['sites']['b']['calls']) for x in ac][0]==[(x['total_calls'],x['sites']['b']['calls']) for x in ac][1];assert bc[0]['total_calls']==bc[1]['total_calls']<=ac[0]['sites']['b']['calls']
        rows.append(dict(cohort=case,observations=obs,alloc_reduction_pct=reduction,peak_increase_pct=peak,aa_spread_pct=aa));(ROOT/'evidence/economics.json').write_text(json.dumps(rows,indent=2)+'\n');print('economics',case,reduction,peak,aa,flush=True)
    ok=all(r['alloc_reduction_pct']>=10 and r['peak_increase_pct']<=5 and r['aa_spread_pct']<=2 for r in rows[:2]) and rows[2]['alloc_reduction_pct']>=-1 and rows[2]['peak_increase_pct']<=5 and rows[2]['aa_spread_pct']<=2
    assert ok,('negative economic gate; archive, no retune',rows)
def full():
    for s in ('parser.xsh','control_parser.xsh','function_parser.xsh','numeric.xsh','schemas.xsh','full_compare.xsh','qualify_family.xsh','qualify_additional.xsh','fuel_controls.xsh','type_controls.xsh','stage1_compare.xsh','stage1_types.xsh','family_census.xsh'):check('candidate',s)
    # Complete historical corpus, explicit existing Stage1 superseding single row,
    # both outer routes and the original four logical execution modes internally.
    for r in csv.DictReader((ROOT/'historical-cases.tsv').open(),delimiter='\t'):
        name=r['file'];path=ROOT/'historical'/name;assert sha(path.read_bytes())==r['sha256']
        if name=='schema135-090.json':path=fixture('schema135-090.superseding')
        for route in ('default','forced'):
            exact_expected(run(f'{name}.full.{route}','candidate','full_compare.xsh',(path,),route),f'{name}.composed.historical')
    for n in ('full-family-cases','extension-controls','preregistered-cases','feature-cases','additional-controls-final'):
        for budget in (4096,16384):
            for route in ('default','forced'):
                s='qualify_additional.xsh' if n=='additional-controls-final' else 'qualify_family.xsh';key=f'{n}.{budget}.{route}'
                exact_expected(run(key,'candidate',s,(fixture(n),budget),route),key+'.composition')
    for n in ('fuel_controls.xsh','type_controls.xsh'):
        for route in ('default','forced'):key=f'{n}.{route}';exact_expected(run(key,'candidate',n,(),route),key+'.composition')
    for n in ('stage1','scope-extension'):
        fixture_name='stage1-cases' if n=='stage1' else n
        for budget in (4096,16384):
            for route in ('default','forced'):
                key=f'{n}.{budget}.{route}';exact_expected(run(key,'candidate','stage1_compare.xsh',(fixture(fixture_name),budget),route),key)
    for route in ('default','forced'):
        exact_expected(run(f'family-census.{route}','candidate','family_census.xsh',(fixture('tr-family'),),route),f'family-census.{route}')
        for n in ('owned-program-controls','legacy-nested-schema-control'):
            exact_expected(run(f'{n}.{route}','candidate','stage1_types.xsh',(fixture(n),),route),f'{n}.{route}')
    for case in (*AWAY,'refusal-controls'):
        for route in ('default','forced'):
            a,b=[run(f'{case}.{mode}.fuel.{route}',mode,'fuel_compare.xsh',(fixture(case),),route) for mode in ('baseline','candidate')];assert a==b

def interrupts():
    observed=[]
    for mode in ('baseline','candidate'):
        cwd=ROOT/mode
        assert (cwd/'fleet-bytes-cases.json').read_bytes()==fixture('fleet-bytes-cases').read_bytes()
        for route in ('default','forced'):
            ready=ROOT/'evidence'/f'{mode}.{route}.positive.ready';assert not ready.exists()
            out=run(f'outer.{mode}.{route}.complete',mode,'interrupt_runner.xsh',('once',ready),route);assert ready.read_text()=='ready' and out==b'completed\n'
            ready=ROOT/'evidence'/f'{mode}.{route}.signal.ready';assert not ready.exists();env=dict(ENV)
            if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
            guard();proc=sp.Popen(['nice','-n','10',str(BINARY/'xsh'),'interrupt_runner.xsh','--','once',str(ready)],cwd=cwd,env=env,stdout=sp.PIPE,stderr=sp.PIPE,preexec_fn=limit)
            try:
                deadline=time.monotonic()+20
                while not ready.exists() and proc.poll() is None and time.monotonic()<deadline:time.sleep(.005)
                assert ready.exists() and proc.poll() is None;time.sleep(.02);assert proc.poll() is None
                proc.terminate();stdout,stderr=proc.communicate(timeout=20);row=dict(mode=mode,route=route,status=proc.returncode,stdout=stdout.decode(),stderr=stderr.decode());observed.append(row);print(row,flush=True);assert proc.returncode==3 and not stdout and not stderr
            finally:
                if proc.poll() is None:proc.kill();proc.communicate()
    (ROOT/'evidence/interrupts.json').write_text(json.dumps(observed,indent=2)+'\n')
if __name__=='__main__':
    verify();{'semantic':semantic,'economics':economics,'full':full,'interrupts':interrupts}[sys.argv[1]]()
