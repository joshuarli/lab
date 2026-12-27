import hashlib, json, os, pathlib, resource, shutil, signal, stat, subprocess, sys, tarfile, time
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve()
TOOLS=Path(sys.argv[2]).resolve()
ARCH=Path(sys.argv[3]).resolve()
ROOT.mkdir(parents=True,exist_ok=False)
BINS={'xsh':'67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d','xsht':'07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'}
CASES={'xts':('bdde57014a1eab1e9d38f08740df59dc3d599c02ac51bdebb758b02c27a09fe0','src/xts.xsh','--help','src/core/model.xsh'),'xld':('8855121130d7e90d33e2e5202b2b39554164a0f1883d3d65c819c10478ad906d','src/main.xsh','--version','src/cli/identity.xsh')}
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
for n,s in BINS.items():assert digest(TOOLS/n)==s
deadline=time.monotonic()+600
rows=[]
def manifest(d):
    found={}
    for p in sorted(d.rglob('*')):
        if p.is_symlink():raise RuntimeError('unexpected source symlink: '+str(p))
        if p.is_file(): found[str(p.relative_to(d))]=[digest(p),stat.S_IMODE(p.stat().st_mode)]
    return found
def cache_size(p):
    fs=[f for f in p.rglob('*') if f.is_file() and not f.is_symlink()]
    return len(fs),sum(f.stat().st_size for f in fs)
def save():
    (ROOT/'results.raw.json').write_text(json.dumps(rows,indent=2))
def run(tag,case,tool,base,cache,receipt=False,stats=False):
    assert time.monotonic()<deadline,'campaign timeout'
    prefix=ROOT/'raw'/case/tag
    prefix.parent.mkdir(parents=True,exist_ok=True)
    env={k:v for k,v in os.environ.items() if not k.startswith('XSH_')}
    env.update(XSH_MODULE_PATH='.',XSH_PREPARED_CACHE=str(cache),TMPDIR=str(ROOT/'tmp'))
    if receipt:env['XSH_PREPARED_CACHE_RECEIPT']=str(prefix)+'.receipt'
    argv=[str(TOOLS/tool)]
    if stats:argv += ['runtime-stats','--json',str(prefix)+'.stats']
    argv += [CASES[case][1],'--',CASES[case][2]]
    t0=time.monotonic_ns()
    with open(str(prefix)+'.out','wb') as stdout, open(str(prefix)+'.err','wb') as stderr:
        p=subprocess.Popen(argv,cwd=base,env=env,stdout=stdout,stderr=stderr,start_new_session=True)
        while True:
            pid,status,usage=os.wait4(p.pid,os.WNOHANG)
            if pid:break
            if time.monotonic_ns()-t0>60_000_000_000 or time.monotonic()>deadline:
                os.killpg(p.pid,signal.SIGKILL);pid,status,usage=os.wait4(p.pid,0)
                p.returncode=os.waitstatus_to_exitcode(status);raise RuntimeError('call timeout '+tag)
            time.sleep(.001)
        p.returncode=os.waitstatus_to_exitcode(status)
    elapsed=time.monotonic_ns()-t0
    out=Path(str(prefix)+'.out').read_bytes();err=Path(str(prefix)+'.err').read_bytes()
    record=dict(tag=tag,case=case,tool=tool,tree=base.name,rc=p.returncode,stdout_sha=sha(out),stderr_sha=sha(err),stdout_len=len(out),stderr_len=len(err),wall_ms=elapsed/1e6,cpu_ms=1000*(usage.ru_utime+usage.ru_stime),rss_kib=usage.ru_maxrss)
    if cache!='off':record['cache_files'],record['cache_bytes']=cache_size(cache)
    if receipt:
        rp=Path(str(prefix)+'.receipt')
        record['receipt']=[json.loads(x) for x in rp.read_text().splitlines()] if rp.exists() else []
    if stats:
        sp=Path(str(prefix)+'.stats')
        record['stats']=json.loads(sp.read_text()) if sp.exists() else None
    rows.append(record);save()
    print(case,tool,tag,record['rc'],round(record['wall_ms'],1),[(r.get('entry'),r.get('policy')) for r in record.get('receipt',[])],flush=True)
    return p.returncode,out,err
def mkcache(tag):
    cache=ROOT/'cache'/tag;cache.mkdir(mode=0o700,parents=True,exist_ok=False);return cache
(ROOT/'tmp').mkdir(mode=0o700)
for case,(s,script,arg,mut) in CASES.items():
    archive=ARCH/(case+'.tgz');assert digest(archive)==s
    trees={}
    for name in ['A','B']:
        dest=ROOT/'source'/case/name;dest.mkdir(parents=True)
        with tarfile.open(archive) as t:
            # Verified archive, data-only extraction; preserve root-stripped actual path.
            t.extractall(dest,filter='data')
        tops=list(dest.iterdir());assert len(tops)==1 and tops[0].is_dir()
        inner=tops[0]; temp=dest.parent/(name+'.move');inner.rename(temp);dest.rmdir();temp.rename(dest)
        assert (dest/script).is_file() and (dest/mut).is_file()
        trees[name]=dest
    orig=manifest(trees['A']);assert orig==manifest(trees['B'])
    (ROOT/(case+'-source-manifest.json')).write_text(json.dumps(orig,sort_keys=True))
    for tool in ['xsh','xsht']:
        stats=(tool=='xsht')
        off=run(tool+'-offA',case,tool,trees['A'],'off',True,stats)
        other=run(tool+'-offB',case,tool,trees['B'],'off',True,stats)
        assert off==other and off[0]==0 and not off[2],('off oracle',case,tool)
        cache=mkcache(case+'-'+tool+'-receipts')
        for step in ['A1','A2','A3','B1','B2','B3','A4']:
            assert run(tool+'-'+step,case,tool,trees[step[0]],cache,True,stats)==off,(case,tool,step)
        if tool=='xsh':
            p=trees['A']/mut;before=p.read_bytes();st=p.stat()
            os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns+1_000_000_000))
            assert run('touch',case,tool,trees['A'],cache,True)==off
            rep=p.with_name(p.name+'.lab28-tmp');rep.write_bytes(before);rep.chmod(stat.S_IMODE(st.st_mode));os.replace(rep,p)
            assert run('identical-replace',case,tool,trees['A'],cache,True)==off
            prior=p.stat()
            p.write_bytes(before+b'\xff');os.utime(p,ns=(prior.st_atime_ns,prior.st_mtime_ns))
            try:
                bad=run('invalid-cached',case,tool,trees['A'],cache,True)
                bad_off=run('invalid-off',case,tool,trees['A'],'off',True)
                assert bad[0]!=0 and bad==bad_off,('invalid mismatch',case,bad,bad_off)
            finally:
                p.write_bytes(before);p.chmod(stat.S_IMODE(st.st_mode));os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
            assert run('restore',case,tool,trees['A'],cache,True)==off
    assert orig==manifest(trees['A'])==manifest(trees['B'])
    # Separate ordinary, uninstrumented process measurements; preserve raw timings.
    reference=(0,(ROOT/'raw'/case/'xsh-offA.out').read_bytes(),(ROOT/'raw'/case/'xsh-offA.err').read_bytes())
    for i in range(5):
        cache=mkcache(case+'-timing-'+str(i))
        for step in ['A1','A2','A3','B1','B2','B3','A4']:
            assert run('timing-'+str(i)+'-'+step,case,'xsh',trees[step[0]],cache)==reference
        # Disposable trial cache is done; measured size was retained.
        shutil.rmtree(cache)
save()
print('DONE',len(rows),flush=True)
