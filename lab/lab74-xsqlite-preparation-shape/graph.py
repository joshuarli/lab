#!/usr/bin/env python3
import hashlib,json,pathlib,os,signal,subprocess,tarfile,time
P=pathlib.Path
W=P.cwd()/'lab74-preparation-shape'
SRC=W/'source';RAW=W/'raw'
PIN=P.cwd()/'lab29-xsqlite'
X=PIN/'bin/xsht'
ENTRIES={
 'src/sql/token.xsh':'e99f96c6b8fdf2425e54d21ce9e7be36cf0665f7e1311c65772b6b2dafa85b5e',
 'src/sql/parser.xsh':'609bf99f97df741c5dff39af476356c675d07b17343776e8be79d5fee1a7930c',
 'src/rel/expr.xsh':'c9f9f722bdaf026f1f2f1f5183c7d04404bc0175622957c704b8a48ab850a2c0',
 'src/storage/tree/table.xsh':'4b1e17688fb50f6bccf6ec427276c8c39328084867626820f6c58ce7e4c469ad',
 'src/cli/main.xsh':'6aa7fcd3af5edde4747a7b6d74827be58f0c5965a0de53ce1ba8de4388230c15'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def memory():
    k=int(next(l.split()[1] for l in P('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))
    return k
def guarded(kind,name,argv,cwd,timeout):
    root=RAW/name;root.mkdir()
    env={'PATH':'/usr/bin:/bin','LANG':'C','HOME':str(root/'home'),'TMPDIR':str(root/'tmp'),'XDG_CACHE_HOME':str(root/'cache'),'XSH_PREPARED_CACHE':'off','XSH_MODULE_PATH':str(SRC)}
    for p in [root/'home',root/'tmp',root/'cache']:p.mkdir()
    samples=[memory()]; assert samples[0]>=1572864
    reason=None
    with open(root/'stdout','wb') as out,open(root/'stderr','wb') as err:
        proc=subprocess.Popen(['nice','-n','10',*argv],cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
        started=time.monotonic()
        while proc.poll() is None:
            sample=memory();samples.append(sample)
            if sample<1572864:reason='memory'
            elif time.monotonic()-started>timeout:reason='timeout'
            if reason:
                try: os.killpg(proc.pid,signal.SIGTERM)
                except ProcessLookupError: pass
                try: proc.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    try: os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError: pass
                break
            time.sleep(.2)
        code=proc.wait(); samples.append(memory())
    rec={'kind':kind,'argv':argv,'status':code,'guard':reason,'minimum_mem_kib':min(samples),'sample_count':len(samples)}
    (root/'receipt.json').write_text(json.dumps(rec,sort_keys=True)+'\n')
    if reason or samples[-1]<1572864: raise RuntimeError(f'guard {rec}')
    return root,rec
def manifest():
    return {str(p.relative_to(SRC)):sha(p.read_bytes()) for p in sorted((SRC/'src').rglob('*.xsh'))}
def main():
    assert sha(X.read_bytes())=='8502c2acea8e7f5693e133e20ed5ed93f984c4c9473966bc4c968987d0d67bf9'
    assert sha((PIN/'bin/xsh').read_bytes())=='d81aadbe100f9aa2587c44f949ebdddef01c73295a88216d4d32f78fab4d8a8c'
    arc=PIN/'xsqlite.tar.gz'
    assert sha(arc.read_bytes())=='725c1271b37f921b03ffd72f28626c7e4c2d825952cfdc7b19b5afd27e214787'
    SRC.mkdir();RAW.mkdir()
    prefix='xsqlite-53fc58e261b5eb5739cd6c0b557250f4e0ff9756/'
    expected={}
    with tarfile.open(arc) as t:
        for m in t:
            if not m.isfile() or not m.name.startswith(prefix): continue
            name=m.name.removeprefix(prefix)
            if not ((name.startswith('src/') and name.endswith('.xsh')) or name=='xsht-config.ini'): continue
            p=P(name);assert '..' not in p.parts and not p.is_absolute()
            data=t.extractfile(m).read()
            assert (PIN/'src'/p).read_bytes()==data
            out=SRC/p;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data)
            if name.startswith('src/'): expected[name]=sha(data)
    assert manifest()==expected
    assert all(expected[k]==v for k,v in ENTRIES.items())
    (RAW/'sources.json').write_text(json.dumps(expected,sort_keys=True)+'\n')
    shape={}
    for i,entry in enumerate(ENTRIES):
        root,rec=guarded('graph',f'graph-{i}',[str(X),'module-graph','--root',str(SRC),'--entry',entry],SRC,30)
        assert rec['status']==0 and not (root/'stderr').read_bytes(), (entry,rec,(root/'stderr').read_text())
        g=json.loads((root/'stdout').read_bytes())
        assert g['entries']==[entry]
        N={n['path']:n for n in g['modules']}
        assert len(N)==len(g['modules']) and set(N)<=expected.keys()
        E={n:[x['path'] for x in v['imports'] if x['resolution']=='file'] for n,v in N.items()}
        assert all(d in N for deps in E.values() for d in deps)
        indegree={n:sum(n in set(deps) for deps in E.values()) for n in N}
        def reach(n):
            seen=set();pending=[n]
            while pending:
                x=pending.pop()
                if x not in seen:seen.add(x);pending.extend(E[x])
            return seen
        totalbytes=sum((SRC/n).stat().st_size for n in N)
        closure_sum=sum(len(reach(n)) for n in N)
        metrics={'entry':entry,'units':len(N),'unique_source_bytes':totalbytes,'unique_source_lines':sum(len((SRC/n).read_bytes().splitlines()) for n in N),
          'direct_file_edges':sum(len(e) for e in E.values()),'multiple_parent_nodes':sorted(n for n,x in indegree.items() if x>=2),
          'excess_parent_refs':sum(max(0,x-1) for x in indegree.values()),'summed_closure_units':closure_sum,'closure_excess_over_unique':closure_sum-len(N),
          'standard_imports':sum(x['resolution']=='standard' for v in N.values() for x in v['imports']),
          'library_imports':sum(x['resolution']=='library' for v in N.values() for x in v['imports']),
          'source_hashes':{n:expected[n] for n in N},'indegrees':indegree,'admitted_by_size':entry!='src/cli/main.xsh' and len(N)<=24 and totalbytes<=600000}
        shape[entry]=metrics
        print(entry,{k:v for k,v in metrics.items() if k not in ('source_hashes','indegrees','multiple_parent_nodes')},flush=True)
    assert manifest()==expected
    (RAW/'shape.json').write_text(json.dumps(shape,sort_keys=True)+'\n')
if __name__=='__main__':main()
