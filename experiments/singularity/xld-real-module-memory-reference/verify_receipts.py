"""Portable, read-only metadata verifier. Never executes archive members."""
from pathlib import Path, PurePosixPath
import hashlib, json, tarfile
P=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        assert k not in out,k
        out[k]=v
    return out
def J(b):
    return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def manifest(b):
    out={}
    for line in b.decode().splitlines():
        h,n=line.split('  ',1)
        assert len(h)==64 and all(c in '0123456789abcdef' for c in h)
        assert n not in out and str(PurePosixPath(n))==n and not n.startswith('/') and '..' not in PurePosixPath(n).parts
        out[n]=h
    return out
bundle=manifest((P/'BUNDLE.sha256').read_bytes())
assert set(bundle)=={'ARCHIVE-MANIFEST.sha256','EVIDENCE.tar.gz','RESULTS.md','REPRODUCE.md','verify_receipts.py'}
for n,h in bundle.items():assert H((P/n).read_bytes())==h,n
archive=manifest((P/'ARCHIVE-MANIFEST.sha256').read_bytes())
data={}
with tarfile.open(P/'EVIDENCE.tar.gz','r:gz') as t:
    for m in t:
        assert m.isfile() and m.name not in data and m.name in archive and 0<=m.size<=2*1024**2
        assert str(PurePosixPath(m.name))==m.name and not m.name.startswith('/') and '..' not in PurePosixPath(m.name).parts
        f=t.extractfile(m); assert f is not None
        b=f.read(); assert len(b)==m.size and H(b)==archive[m.name]
        assert b'/workspace/scratch' not in b and b'/home/agent' not in b and b'\x00' not in b
        data[m.name]=b
assert set(data)==set(archive) and len(data)==41
inputs=manifest(data['INPUTS.sha256']); raw=manifest(data['RAW-RECEIPTS.sha256'])
assert H(data['INPUTS.sha256'])=='a71586a3831884fbf2d719dd5b52a96b0981b41ae895bd5415809b4f182f7546'
assert H(data['RAW-RECEIPTS.sha256'])=='7e938c6331b92ff9fef462edd69c665b77845614b7f51a1c203e8bd5be7a899d'
assert len(inputs)==5 and len(raw)==32
assert set(data)==set(inputs)|set(raw)|{'INPUTS.sha256','RAW-RECEIPTS.sha256','NORMALIZATION.json','INDEPENDENT-REVIEW.md'}
for n,h in inputs.items():assert H(data[n])==h,n
normal=J(data['NORMALIZATION.json'])
assert len(normal)==8 and len({x['path'] for x in normal})==8
norm={x['path']:x for x in normal}
for n,h in raw.items():
    if n not in norm:assert H(data[n])==h,n;continue
    x=norm[n];assert n.endswith('.receipt.json') and x['original_sha256']==h and x['normalized_sha256']==H(data[n]) and x['normalized_bytes']==len(data[n]) and x['original_bytes']>0
    r=J(data[n])
    assert set(x['alias_replacements'])=={'/EXPERIMENT-ROOT','/PINNED-XSH34D13701'}
    assert x['alias_replacements']['/EXPERIMENT-ROOT']==(4 if n.startswith('evidence/runtime.') else 3)
    assert x['alias_replacements']['/PINNED-XSH34D13701']==1
    for alias,count in x['alias_replacements'].items():assert data[n].count(alias.encode())==count
    assert x['original_bytes']>x['normalized_bytes']
    assert set(r['env'])=={'PATH','LC_ALL','HOME','TMPDIR','XSH_PREPARED_CACHE','XSH_MODULE_PATH'}
I=J(data['TOOL-IDENTITY.json'])
assert I['xld_source']=='06891508569ae694f8945ef79b8352e48408ee25' and I['xsh_release']=='34d13701b43f9850420efc98e68b0f87bec74565'
assert I['xsh_sha256']=='97807843b025a8194718a85f7beb5da2a6678261fa739e20995b1ab5bb6d4ad8'
assert I['xsht_sha256']=='2ef6ee8fd31b3134ad2c1e617271bf8cdc4830fca0226b665c8cca8d289e1fd9'
assert I['tool_source']=={'crates/xsht/src/stats.rs':'0dc15aaabb0a26cac5d80c615a15607663a9e730','src/frontend_stats.rs':'52c8810a6c40279d5568f42f9107f16304234053','src/mem_track.rs':'05a91cf6c588bc97f706defc0f8ed1d47dbcf481','src/runtime_stats.rs':'f504e5043c597833dcf4080bdeafa59005037e48'}
assert I['inputs']['table.xsh']['git']=='3da6f1232bdd438ece75b6ed1b137331692ccdc4'
assert I['inputs']['cpp.xsh']['git']=='0d61b024b3045d4caa465647ff95e3d776224470'
for n,x in I['inputs'].items():
    b=data['source/'+n]
    assert len(b)==x['bytes'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['git']
    assert not any(l.startswith('use ') for l in b.decode().splitlines())
    assert sum(l.startswith(('pure ','export pure ','proc ','export proc ','stream ','export stream ')) for l in b.decode().splitlines())==x['callable_min']
assert data['controller.exit']==b'0\n' and not data['controller.stderr']
assert data['controller.stdout'].decode().splitlines()==[f'{kind}.{tag} {n} rc0' for kind in ('frontend','runtime') for tag,n in [('A1','table.xsh'),('B1','cpp.xsh'),('B2','cpp.xsh'),('A2','table.xsh')]]
STAGES=['tokens','cst','ast_check','lower','after_drop']
PHASES=['project_parse_load_exclusive','check_solve_fact_build_exclusive','declaration_publication_exclusive','lower_verify_install_exclusive','preparation_other_exclusive']
COMPONENTS=['token_retained_bytes','cst_retained_bytes','ast_retained_bytes','semantic_retained_bytes','source_map_retained_bytes','lowered_retained_bytes','dynamic_symbol_bytes','retained_after_drop_bytes']
COUNTS=['token_count','cst_node_count','ast_stmt_count','ast_expr_count','ast_pattern_count','ast_type_count','ast_extra_items','semantic_type_count','function_body_check_entries','lowered_function_count','lowered_constructed_functions','lowered_statement_count','lowered_expression_count','lowered_pattern_count','lowered_blocker_events','dynamic_symbol_count']
def num(v):assert type(v)is int and v>=0;return v
def read(kind,tag,n):
    s=f'evidence/{kind}.{tag}'
    r=J(data[s+'.receipt.json']);out=data[s+'.stdout'];err=data[s+'.stderr']
    assert r['rc']==0 and r['timedout'] is False and not err and r['max_rss_kib']>0
    assert r['stdout_sha256']==H(out) and r['stderr_sha256']==H(err)
    assert r['cwd']=='/EXPERIMENT-ROOT/source'
    assert r['env']=={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':'/EXPERIMENT-ROOT/home','TMPDIR':'/EXPERIMENT-ROOT/tmp','XSH_PREPARED_CACHE':'off','XSH_MODULE_PATH':'.'}
    cmd=['nice','-n','10','/PINNED-XSH34D13701/xsht']
    if kind=='frontend':
        assert r['command']==cmd+['frontend-stats','--json',n] and r['report_sha256'] is None
        d=J(out);assert d['tracking_active'] is True and d['roots']==[n] and len(d['files'])==1
        f=d['files'][0];assert f['path']==n and f['source_bytes']==I['inputs'][n]['bytes'] and f['diagnostics']==0
        assert f['lowered_function_count']==f['lowered_constructed_functions']==I['inputs'][n]['callable_min'] and f['lowered_blocker_events']==0 and f['lowered_retained_estimated'] is False
        assert [x['name'] for x in f['stages']]==STAGES and all(x['tracking_active'] is True for x in f['stages'])
        for k in COMPONENTS+COUNTS:num(f[k])
        for x in f['stages']:
            for k in ('retained_bytes','item_count','peak_bytes','alloc_count','alloc_bytes'):num(x[k])
        assert f['stages'][-1]['retained_bytes']==f['retained_after_drop_bytes']
        assert all(f['inference_work'][k]==0 for k in ('fresh_variables','successful_generic_call_resolutions','generalization_binding_clones'))
        v={'components':{k:f[k]for k in COMPONENTS},'counts':{k:f[k]for k in COUNTS},'inference_work':f['inference_work'],'ast_tables':f['ast_tables'],'stages':f['stages']}
    else:
        assert not out and r['report_sha256']==H(data[s+'.profile.json'])
        assert r['command']==cmd+['runtime-stats','--json','/EXPERIMENT-ROOT/'+s+'.profile.json',n]
        d=J(data[s+'.profile.json']);assert d['tracking_active'] is True and d['status']==0 and d['stdout_bytes']==d['stderr_bytes']==0
        for name in ('construction','controller','execution'):
            for k in ('live_bytes','peak_bytes','alloc_count','alloc_bytes'):num(d[name][k])
        a=d['allocation_by_phase'];assert set(a)==set(PHASES)
        for k in ('alloc_count','alloc_bytes'):
            assert sum(num(a[n][k])for n in PHASES)==d['construction'][k]
        for k in ('wall_time_ns','cpu_time_ns'):
            t=d[k]
            assert sum(num(t[n]) for n in PHASES)==t['preparation_inclusive']
            assert t['execution_exclusive']+t['finish_exclusive']==t['execution_finish_exclusive']
            assert t['preparation_inclusive']+t['execution_finish_exclusive']+t['unattributed']==t['run_inclusive']
        v={k:d[k]for k in ('construction','controller','execution','workers','allocation_by_phase','wall_time_ns','cpu_time_ns')}
    return {'sample':v,'process_max_rss_kib':r['max_rss_kib']}
summary=J(data['evidence/summary.json'])
for kind in ('frontend','runtime'):
    obs={tag:read(kind,tag,n)for tag,n in [('A1','table.xsh'),('B1','cpp.xsh'),('B2','cpp.xsh'),('A2','table.xsh')]}
    for name,a,b in [('table','A1','A2'),('cpp','B1','B2')]:
        x,y=obs[a]['sample'],obs[b]['sample'];metrics={}
        if kind=='frontend':
            for k in ('counts','inference_work','ast_tables'):assert x[k]==y[k]
            assert [z['item_count']for z in x['stages']]==[z['item_count']for z in y['stages']]
            for k in COMPONENTS:metrics[k]=[x['components'][k],y['components'][k]]
            for i,n in enumerate(STAGES):
                for k in ('retained_bytes','peak_bytes','alloc_count','alloc_bytes'):metrics[n+'.'+k]=[x['stages'][i][k],y['stages'][i][k]]
        else:
            for n in ('construction','controller','execution'):
                for k in ('live_bytes','peak_bytes','alloc_count','alloc_bytes'):metrics[n+'.'+k]=[x[n][k],y[n][k]]
            for n in PHASES:
                for k in ('alloc_count','alloc_bytes'):metrics[n+'.'+k]=[x['allocation_by_phase'][n][k],y['allocation_by_phase'][n][k]]
        metrics['process_max_rss_kib']=[obs[a]['process_max_rss_kib'],obs[b]['process_max_rss_kib']]
        assert all(v[0]==v[1] for v in metrics.values())
        expected={'metrics':{k:{'raw':v,'spread_pct':0,'repeatable':True}for k,v in metrics.items()},'samples':[obs[a],obs[b]]}
        assert summary[kind][name]==expected
# Haupt results independently pinned in the report, not derived from guessed performance.
for kind,name,expected in [
 ('frontend','table',{'ast_retained_bytes':48180,'semantic_retained_bytes':270315,'lowered_retained_bytes':78934,'retained_after_drop_bytes':1431696,'ast_check.alloc_bytes':6649875,'ast_check.alloc_count':30979,'ast_check.peak_bytes':2607182,'lower.alloc_bytes':2685197,'lower.alloc_count':9296,'lower.peak_bytes':2583491,'process_max_rss_kib':31580}),
 ('frontend','cpp',{'ast_retained_bytes':238969,'semantic_retained_bytes':5912744,'lowered_retained_bytes':599774,'retained_after_drop_bytes':2751052,'ast_check.alloc_bytes':30009469,'ast_check.alloc_count':133477,'ast_check.peak_bytes':10888573,'lower.alloc_bytes':14937200,'lower.alloc_count':81191,'lower.peak_bytes':10480265,'process_max_rss_kib':43312}),
 ('runtime','table',{'construction.alloc_bytes':8714342,'construction.alloc_count':37915,'construction.live_bytes':1358043,'construction.peak_bytes':2408518,'check_solve_fact_build_exclusive.alloc_bytes':4810003,'check_solve_fact_build_exclusive.alloc_count':14637,'lower_verify_install_exclusive.alloc_bytes':1992523,'lower_verify_install_exclusive.alloc_count':7106,'process_max_rss_kib':32104}),
 ('runtime','cpp',{'construction.alloc_bytes':41166040,'construction.alloc_count':194889,'construction.live_bytes':1949211,'construction.peak_bytes':10054431,'check_solve_fact_build_exclusive.alloc_bytes':27227754,'check_solve_fact_build_exclusive.alloc_count':113260,'lower_verify_install_exclusive.alloc_bytes':10806211,'lower_verify_install_exclusive.alloc_count':62125,'process_max_rss_kib':42092})]:
    for k,v in expected.items():assert summary[kind][name]['metrics'][k]['raw']==[v,v],(kind,name,k)
print('PASS: 41 archive files, 5 input hashes, 32 original raw records, 8 normalized receipt aliases, 8 actual samples, all repeat metrics exact; phase counts/bytes/time partitions conserved. No measurement replay.')
