#!/usr/bin/env python3
"""Separately preregistered graph-only bridge; original aef stats unchanged."""
import json,re,pathlib
from graph import W,SRC,RAW,PIN,X,ENTRIES,sha,manifest,guarded
NEW=P.cwd()/'singularity-mir-trancheA-cases-4201fdd5/release4201-bin/xsht' if False else W.parent/'singularity-mir-trancheA-cases-4201fdd5/release4201-bin/xsht'
assert sha(NEW.read_bytes())=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
assert sha(X.read_bytes())=='8502c2acea8e7f5693e133e20ed5ed93f984c4c9473966bc4c968987d0d67bf9'
expected=json.loads((RAW/'sources.json').read_text())
assert manifest()==expected
assert json.loads((RAW/'graph-0/receipt.json').read_text())['status']==2
assert (RAW/'graph-0/stderr').read_text()=="xsht: unknown command 'module-graph'\n"
shape={}
for i,(entry,hash_) in enumerate(ENTRIES.items()):
    assert expected[entry]==hash_
    root,rec=guarded('supplemental-graph4201',f'graph4201-{i}',[str(NEW),'module-graph','--root',str(SRC),'--entry',entry],SRC,30)
    assert rec['status']==0 and not (root/'stderr').read_bytes(), (entry,rec,(root/'stderr').read_text())
    g=json.loads((root/'stdout').read_bytes())
    assert g['entries']==[entry]
    N={n['path']:n for n in g['modules']}
    assert len(N)==len(g['modules']) and set(N)<=expected.keys()
    E={}
    observed=[]
    for n,v in N.items():
        path=SRC/n
        assert path.is_file() and not path.is_symlink() and path.resolve()==path
        raw=path.read_text()
        names=[]
        for line in raw.splitlines():
            if line.startswith('use '):
                m=re.fullmatch(r'use ([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)(?: as [A-Za-z_][A-Za-z0-9_]*)?',line)
                assert m,line
                names.append(m[1])
        assert names==[x['name'] for x in v['imports']],(n,names,v['imports'])
        deps=[]
        for x in v['imports']:
            if x['name'].startswith('src.'):
                rel=pathlib.Path(*x['name'].split('.')).with_suffix('.xsh')
                choices=list(dict.fromkeys([pathlib.Path(n).parent/rel,rel]))
                choices=[p for p in choices if p != pathlib.Path(n)]
                attempts=[]
                for p in choices:
                    candidate=SRC/p
                    # No symlink components, all source archive paths in the isolated tree.
                    assert candidate.resolve(strict=False)==candidate
                    if candidate.is_file():
                        winner=str(p);assert winner in expected and sha(candidate.read_bytes())==expected[winner]
                        attempts.append([str(p),'found',expected[winner]])
                        break
                    assert not candidate.exists() and not candidate.is_symlink()
                    attempts.append([str(p),'missing'])
                else: raise RuntimeError((n,x,'no winner'))
                assert x['resolution']=='file' and x['path']==winner,(n,x,attempts)
                deps.append(winner)
                observed.append({'importer':n,'name':x['name'],'old_source_rule_observations':attempts})
            else:
                assert x['resolution'] in ('standard','library'),(n,x)
        E[n]=deps
    assert all(d in N for deps in E.values() for d in deps)
    indegree={n:sum(n in set(deps) for deps in E.values()) for n in N}
    def reach(n):
        seen=set();pending=[n]
        while pending:
            x=pending.pop()
            if x not in seen:seen.add(x);pending.extend(E[x])
        return seen
    assert reach(entry)==set(N)
    totalbytes=sum((SRC/n).stat().st_size for n in N)
    closure_sum=sum(len(reach(n)) for n in N)
    metrics={'entry':entry,'units':len(N),'unique_source_bytes':totalbytes,'unique_source_lines':sum(len((SRC/n).read_bytes().splitlines()) for n in N),
         'direct_file_edges':sum(len(e) for e in E.values()),'multiple_parent_nodes':sorted(n for n,x in indegree.items() if x>=2),
         'excess_parent_refs':sum(max(0,x-1) for x in indegree.values()),'summed_closure_units':closure_sum,'closure_excess_over_unique':closure_sum-len(N),
         'standard_imports':sum(x['resolution']=='standard' for v in N.values() for x in v['imports']),
         'library_imports':sum(x['resolution']=='library' for v in N.values() for x in v['imports']),
         'source_hashes':{n:expected[n] for n in N},'indegrees':indegree,'admitted_by_size':entry!='src/cli/main.xsh' and len(N)<=24 and totalbytes<=600000}
    shape[entry]=metrics
    (root/'old-static-user-edge-observations.json').write_text(json.dumps(observed,sort_keys=True)+'\n')
    print(entry,{k:v for k,v in metrics.items() if k not in ('source_hashes','indegrees','multiple_parent_nodes')},flush=True)
assert manifest()==expected
(RAW/'shape4201.json').write_text(json.dumps(shape,sort_keys=True)+'\n')
# Report first-column declaration candidates for independent no-execution safety review.
tops={}
for entry,metrics in shape.items():
    if not metrics['admitted_by_size']:continue
    for n in metrics['source_hashes']:
        tops[n]=[[i,line] for i,line in enumerate((SRC/n).read_text().splitlines(),1) if line and not line[0].isspace() and not line.startswith('#')]
(RAW/'top-level-review.json').write_text(json.dumps(tops,sort_keys=True)+'\n')
