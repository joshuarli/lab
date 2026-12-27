#!/usr/bin/env python3
import hashlib,json,os,pathlib,re,shutil,signal,subprocess,time
from collections import Counter
P=pathlib.Path;W=P.cwd()/'lab85-schema-instantiation';SRC=W/'source';R=W/'raw';SRC.mkdir();R.mkdir()
F=json.loads((W/'fixtures.json').read_text())
OLD=W.parent/'lab74-preparation-shape';PIN=W.parent/'lab29-xsqlite';X=PIN/'bin/xsht'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(X.read_bytes())=='8502c2acea8e7f5693e133e20ed5ed93f984c4c9473966bc4c968987d0d67bf9'
assert sha((PIN/'xsqlite.tar.gz').read_bytes())=='725c1271b37f921b03ffd72f28626c7e4c2d825952cfdc7b19b5afd27e214787'
raw=(OLD/'raw/sources.json').read_bytes();assert sha(raw)=='b1f60248fadf1c29851a5982697c2942ceafb7ba89421d54db4af56de19f7aec'
expected=json.loads(raw);assert len(expected)==76
for name,h in expected.items():
    original=(OLD/'source'/name).read_bytes();assert sha(original)==h
    dst=SRC/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(original)
shutil.copyfile(OLD/'source/xsht-config.ini',SRC/'xsht-config.ini')
for name,source in F.items():(SRC/name).write_text(source)
def manifest():return {str(p.relative_to(SRC)):sha(p.read_bytes()) for p in sorted(SRC.rglob('*.xsh'))}
m=manifest();assert all(m[k]==v for k,v in expected.items())
(R/'source-manifest-before.json').write_text(json.dumps(m,sort_keys=True)+'\n')
roots={'actual':'src/sql/expression.xsh','same':'same.xsh','distinct':'distinct.xsh','bad-arg':'bad-arg.xsh','owner-positive':'owner-positive.xsh','owner-negative':'owner-negative.xsh'}
census={}
for name in ['src/sql/expression.xsh','src/sql/parser.xsh']:
    s=(SRC/name).read_text();counts=Counter();rows=[]
    for hit in re.finditer(r'\bStep\[',s):
        start=hit.end();level=1;i=start
        while level:
            assert i<len(s)
            if s[i]=='[':level+=1
            elif s[i]==']':level-=1
            i+=1
        arg=s[start:i-1];line=s.count('\n',0,hit.start())+1
        counts[arg]+=1;rows.append([line,arg])
    sites=[s.count('\n',0,hit.start())+1 for hit in re.finditer(r'\bStep\(',s)]
    census[name]={'step_argument_occurrences':dict(counts),'argument_lines':rows,'constructor_lexical_lines':sites,'constructor_sites':len(sites)}
(R/'source-census.json').write_text(json.dumps(census,sort_keys=True)+'\n')
def memory():return int(next(x.split()[1] for x in P('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
def invoke(case,kind,argv):
    d=R/f'{kind}-{case}';d.mkdir()
    for p in ['home','cache','tmp']:(d/p).mkdir()
    env={'PATH':'/usr/bin:/bin','LANG':'C','HOME':str(d/'home'),'TMPDIR':str(d/'tmp'),'XDG_CACHE_HOME':str(d/'cache'),'XSH_MODULE_PATH':str(SRC),'XSH_PREPARED_CACHE':'off'}
    samples=[memory()];assert samples[0]>=1572864
    reason=None
    with (d/'stdout').open('wb') as out,(d/'stderr').open('wb') as err:
        p=subprocess.Popen(['nice','-n','10',str(X),*argv],cwd=SRC,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
        began=time.monotonic()
        while p.poll() is None:
            free=memory();samples.append(free)
            if free<1572864:reason='memory'
            if time.monotonic()-began>30:reason=reason or 'timeout'
            if reason:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:p.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                break
            time.sleep(.2)
        rc=p.wait();samples.append(memory())
    info={'status':rc,'guard':reason,'min_available_kib':min(samples),'argv':argv}
    (d/'receipt.json').write_text(json.dumps(info,sort_keys=True)+'\n')
    assert not reason and samples[-1]>=1572864,info
    assert manifest()==m
    return d,info
status={}
# Preserve only the exact source-defined summary if this product emits one; no timing interpretation.
summary=r'xsht check: 1 file in [0-9]+\.[0-9]{2}s \(thread time by stage: discover [0-9]+\.[0-9]{2}s(?:, load [0-9]+\.[0-9]{2}s)?(?:, check [0-9]+\.[0-9]{2}s)?(?:, lower [0-9]+\.[0-9]{2}s)?\)\n'
for case,entry in roots.items():
    d,info=invoke(case,'check',['check','--format','json',entry])
    stderr=(d/'stderr').read_text()
    assert not stderr or re.fullmatch(summary,stderr),repr(stderr)
    rows=[json.loads(x) for x in (d/'stdout').read_bytes().splitlines()]
    status[case]={'info':info,'diagnostics':rows}
    (R/'check-summary.json').write_text(json.dumps(status,sort_keys=True)+'\n')
    print(case,'check',info['status'],[(r.get('code'),r.get('file'),r.get('start_line'),r.get('message')) for r in rows],flush=True)
    if case in ['actual','same','distinct','owner-positive']:
        assert info['status']==0 and not rows,(case,rows)
    elif case=='bad-arg':
        assert info['status']==2 and any(x['code']=='check.type-mismatch' and x['file'].endswith('bad-arg.xsh') and x['start_line']==5 for x in rows),rows
    else:
        assert info['status']==2 and any(x['file'].endswith('owner-negative.xsh') and x['start_line']==4 and ('constructor' in str(x) or 'field' in str(x)) for x in rows),rows
stats={}
metrics=['schema_argument_visits','constructor_generalizations','constructor_template_binding_visits','scheme_instantiations','successful_generic_call_resolutions','generalization_type_visits','instantiation_type_visits','generalization_binding_clones','output_type_nodes','evidence_nodes']
for case in ['actual','same','distinct','same-repeat']:
    entry=roots['same' if case=='same-repeat' else case]
    d,info=invoke(case,'frontend',['frontend-stats','--json',entry])
    assert info['status']==0 and not (d/'stderr').read_bytes(),(info,(d/'stderr').read_text())
    data=json.loads((d/'stdout').read_bytes())
    assert data['tracking_active'] is True and len(data['files'])==1
    row=data['files'][0]
    assert P(row['path']).name==P(entry).name and row['source_bytes']==(SRC/entry).stat().st_size and row['diagnostics']==0,row
    assert all(type(row['inference_work'][k])is int and row['inference_work'][k]>=0 for k in metrics)
    vals={k:row['inference_work'][k] for k in metrics}
    stats[case]={'info':info,'file':row['path'],'source_bytes':row['source_bytes'],'function_body_check_entries':row['function_body_check_entries'],'inference_work':vals,'diagnostics':row['diagnostics']}
    print(case,'frontend logical',stats[case],flush=True)
    (R/'frontend-summary.json').write_text(json.dumps(stats,sort_keys=True)+'\n')
assert stats['same']['inference_work']==stats['same-repeat']['inference_work'] and stats['same']['function_body_check_entries']==stats['same-repeat']['function_body_check_entries']
assert manifest()==m
(R/'source-manifest-after.json').write_text(json.dumps(m,sort_keys=True)+'\n')
(R/'gate-status').write_text('all 6 checks, 4 frontend diagnostic invocations passed; repeat equal\n')
