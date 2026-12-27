"""Offline archived frontend-stats readback; never runs XSH or the controller."""
from pathlib import Path,PurePosixPath
import base64,hashlib,io,json,tarfile
P=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
G=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:assert k not in d;k0=k;d[k0]=v
    return d
def dec(b):return json.loads(b,object_pairs_hook=unique,parse_constant=lambda k:(_ for _ in ()).throw(ValueError(k)))
def manifest(b):
    d={}
    for l in b.decode().splitlines():
        h,n=l.split('  ',1);assert n not in d;d[n]=h
    return d
def archive(m):
    paths=sorted(P.glob(m['archive']+'.base64.part-*'));assert len(paths)==m['parts']
    raw=base64.b64decode(b''.join(x.read_bytes().strip()for x in paths),validate=True)
    assert len(raw)==m['bytes'] and H(raw)==m['sha256']
    out={}
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz')as t:
        for a in t.getmembers():
            q=PurePosixPath(a.name);assert a.isfile() and not q.is_absolute() and '..'not in q.parts and q.as_posix()==a.name and a.name not in out
            assert 0<=a.size<=2*1024**2;out[a.name]=t.extractfile(a).read()
    return out
F,R=map(archive,dec((P/'ARCHIVES.json').read_bytes()));assert len(F)==61 and len(R)==25
assert {n:H(b)for n,b in F.items()}==manifest((P/'FROZEN-ARCHIVE.sha256').read_bytes())
assert {n:H(b)for n,b in R.items()}==manifest((P/'NORMALIZED-RAW.sha256').read_bytes())
orig=manifest((P/'ORIGINAL-RAW.sha256').read_bytes())
norm=dec((P/'PATH-NORMALIZATION.json').read_bytes());changes={x['file']:x for x in norm['records']}
assert len(changes)==8
for n,b in R.items():
    if n in changes:
        x=changes[n];assert orig[n]==x['original_sha256'] and H(b)==x['normalized_sha256'] and len(b)==x['normalized_bytes']
        assert b.count(b'<experiment-root>')==x['experiment_root_substitutions']==3 and b.count(b'<pinned-product>')==x['pinned_product_substitutions']==1
    else:assert H(b)==orig[n]
for m in ('INPUTS.sha256','CONTROLLER.sha256'):
    for n,h in manifest(F[m]).items():assert H(F[n])==h
remote=dec(F['REMOTE-SOURCES.json']);closure=dec(F['CLOSURE.json'])
for m in ('S1','S2','S3'):
    h=F[m+'-head.txt'].decode().strip();assert h==closure[m]['head']
    local=[]
    for l in F[m+'-source.tsv'].decode().splitlines():
        n,blob,sha,sz=l.split('\t');b=F[m+'/'+n]
        assert G(b)==blob and H(b)==sha and len(b)==int(sz)
        local.append([n,blob,int(sz)])
    assert len(local)==15 and sorted(local)==sorted(remote[h])
    assert len(closure[m]['closure'])==8
    for n,x in closure[m]['closure'].items():assert H(F[m+'/'+n])==x['sha256']
S=('tokens','cst','ast_check','lower','after_drop')
C=('token_retained_bytes','cst_retained_bytes','ast_retained_bytes','semantic_retained_bytes','source_map_retained_bytes','lowered_retained_bytes','dynamic_symbol_bytes','retained_after_drop_bytes')
COUNTS=('token_count','cst_node_count','ast_stmt_count','ast_expr_count','ast_pattern_count','ast_type_count','ast_extra_items','semantic_type_count','function_body_check_entries','lowered_function_count','lowered_constructed_functions','lowered_statement_count','lowered_expression_count','lowered_pattern_count','lowered_blocker_events','dynamic_symbol_count')
def metric(values,limit,host=True):
    a=[values[x]for x in ('A1','A2')];b=[values[x]for x in ('B1','B2')]
    def spread(x):return 0 if x[0]==x[1]else 100*abs(x[0]-x[1])/min(x)if min(x)>0 else None
    aa,bb=spread(a),spread(b);rx=[100*(y/x-1)for x in a for y in b]if min(a)>0 else None;dx=[y-x for x in a for y in b]
    return dict(raw=values,aa_spread_pct=aa,bb_spread_pct=bb,all_pair_change_pct_range=[min(rx),max(rx)]if rx is not None else None,all_pair_absolute_delta_range=[min(dx),max(dx)],conservative_change_pct=100*(max(b)/min(a)-1)if min(a)>0 else None,conservative_absolute_delta=max(b)-min(a),repeatability_limit_pct=limit,qualified=host and aa is not None and bb is not None and max(aa,bb)<=limit)
def host(r):
    a=list(map(int,r['before']['cpu'].split()[1:9]));b=list(map(int,r['after']['cpu'].split()[1:9]));d=[y-x for x,y in zip(a,b)]
    assert len(d)==8 and min(d)>=0 and sum(d)>0
    return 100*d[7]/sum(d)
computed=[];table_deltas={}
for a,b in [('S1','S2'),('S2','S3')]:
    pair=a+'-'+b;obs={}
    for l,m in [('A1',a),('B1',b),('B2',b),('A2',a)]:
        n='evidence/'+pair+'.'+l
        r=dec(R[n+'.receipt.json']);d=dec(R[n+'.stdout'])
        assert r['status']==0 and not r['timedout'] and not R[n+'.stderr'] and r['stage']==m
        assert r['command']==['nice','-n','10','<pinned-product>/xsht','frontend-stats','--json','measure.xsh']
        assert r['cwd']=='<experiment-root>/'+m and r['environment']=={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':'<experiment-root>/isolated-home','TMPDIR':'<experiment-root>/isolated-tmp','XSH_PREPARED_CACHE':'off','XSH_MODULE_PATH':'.'}
        assert H(R[n+'.stdout'])==r['stdout_sha256'] and H(R[n+'.stderr'])==r['stderr_sha256']
        assert r['before']['mem_available_kib']>=1536*1024 and r['before']['disk_free']>=300*1024**2 and host(r)==r['host_steal_pct']
        assert d['tracking_active']is True and d['roots']==['measure.xsh'] and len(d['files'])==1
        f=d['files'][0];assert f['path']=='measure.xsh' and f['source_bytes']==656 and f['diagnostics']==0 and f['lowered_retained_estimated']is False
        assert f['lowered_function_count']==f['lowered_constructed_functions']==closure[m]['declared_callable_lower_bound'] and f['lowered_blocker_events']==0
        assert [x['name']for x in f['stages']]==list(S) and all(x['tracking_active']is True for x in f['stages'])
        assert f['retained_after_drop_bytes']==f['stages'][-1]['retained_bytes']
        obs[l]=(r,f)
    def vals(fn):return {l:fn(*x)for l,x in obs.items()}
    cs={k:vals(lambda r,f:f[k])for k in COUNTS}
    its={s:vals(lambda r,f:next(x['item_count']for x in f['stages']if x['name']==s))for s in S}
    assert all(v['A1']==v['A2'] and v['B1']==v['B2']for v in list(cs.values())+list(its.values()))
    metrics={k:metric(vals(lambda r,f:f[k]),2)for k in C}
    for s in S:
        for k in ('retained_bytes','peak_bytes','alloc_count','alloc_bytes'):
            metrics[s+'.'+k]=metric(vals(lambda r,f:next(x[k]for x in f['stages']if x['name']==s)),2)
    st=vals(lambda r,f:host(r));ok=all(v<=5 for v in st.values())
    metrics['process_max_rss_kib']=metric(vals(lambda r,f:r['max_rss_kib']),5)
    metrics['process_cpu_seconds']=metric(vals(lambda r,f:r['cpu_user_seconds']+r['cpu_system_seconds']),5,ok)
    metrics['process_wall_ns']=metric(vals(lambda r,f:r['elapsed_ns']),10,ok)
    assert all(v['qualified']for k,v in metrics.items()if k not in ('process_cpu_seconds','process_wall_ns'))
    assert not metrics['process_cpu_seconds']['qualified'] and not metrics['process_wall_ns']['qualified']
    computed.append(dict(pair=pair,counts=cs,stage_item_counts=its,host_steal_pct=st,metrics=metrics))
    # Reported AST arena table attribution only; no physical retention/RSS attribution.
    aa={x['name']:x for x in obs['A1'][1]['ast_tables']};bb={x['name']:x for x in obs['B1'][1]['ast_tables']}
    assert aa=={x['name']:x for x in obs['A2'][1]['ast_tables']} and bb=={x['name']:x for x in obs['B2'][1]['ast_tables']}
    assert aa.keys()==bb.keys()
    ds=[dict(name=k,items_before=aa[k]['items'],items_after=bb[k]['items'],reported_bytes_before=aa[k]['retained_bytes'],reported_bytes_after=bb[k]['retained_bytes'],delta=bb[k]['retained_bytes']-aa[k]['retained_bytes'])for k in aa if aa[k]['retained_bytes']!=bb[k]['retained_bytes']]
    assert sum(x['delta']for x in ds)==metrics['ast_retained_bytes']['conservative_absolute_delta']
    table_deltas[pair]=ds
assert computed==dec(R['evidence/summary.json'])
assert table_deltas==dec((P/'AST-TABLE-DELTAS.json').read_bytes())
print('61 frozen inputs, 25 raw files, 8 actual frontend-stats children, independent per-pair metrics and AST table deltas verified; no runtime')
