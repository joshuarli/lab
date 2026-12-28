"""New separate local comparator experiment. Invoke only after root grants."""
from pathlib import Path
import hashlib,json,subprocess,resource,re,os
R=Path(__file__).resolve().parent
P=R.parent/'singularity203-private'
F=R/'frozen'
E=R/'evidence'
W=R/'work'
sha=lambda b:hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for key,value in pairs:
        if key in out: raise ValueError('duplicate key')
        out[key]=value
    return out
def decode(raw):
    return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda k: (_ for _ in ()).throw(ValueError(k)))
def equal(a,b):
    if type(a) is not type(b): return False
    if type(a) is dict:return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if type(a) is list:return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return a==b
def load(p):return decode(p.read_bytes())
def verify():
    for line in (R/'INPUTS.sha256').read_text().splitlines():
        digest,name=line.split('  ',1);assert sha((R/name).read_bytes())==digest,name
    for n in ('INPUTS.sha256','amendment/INPUTS.sha256','amendment/original-receipts.sha256','amendment2/INPUTS.sha256','amendment2/prior-amendment-receipts.sha256'):
        for ln in (P/n).read_text().splitlines():
            digest,name=ln.split('  ',1);assert sha((P/name).read_bytes())==digest,name
    assert (F/'cases.json').read_bytes()==(P/'amendment2/actual-work/incumbent-cases.json').read_bytes()
    for n in ('incumbent-stage','incumbent-one-sided-stage'):
        old=(P/'frozen'/f'{n}.xsh').read_text()
        assert old.count('  print json.encode({staged:, combined: attach(staged, case.qualification)})?')==1
        assert (F/f'{n}.xsh').read_text()==old.replace('  print json.encode({staged:, combined: attach(staged, case.qualification)})?','  let combined = attach(staged, case.qualification)\n  print json.encode({staged: staged, combined: combined})?')
    expected=load(F/'expected.json');cases=load(F/'cases.json')
    assert len(expected)==len(cases)==2
    for i,c in enumerate(cases):
        stage=P/'amendment2/actual-work'/f'stage-{i}-default'
        a=(stage/'assets/buildlib-xsh.zip').read_bytes();l=(stage/'xsh-library.lock').read_bytes()
        rev=(P/'amendment2/evidence'/f'git-revision-{i}.stdout').read_text().strip()
        tag='release-'+rev
        source=dict(source_revision=rev,release_tag=tag,archive_url='https://github.com/laputa-systems/buildlib/releases/download/'+tag+'/buildlib-xsh.zip',state='staged-only')
        artifact=dict(archive_bytes=len(a),archive_sha256=sha(a),library_lock_sha256=sha(l))
        q=dict(qualified_revision=rev,qualified_archive_sha256=sha(a),qualified_lock_sha256=sha(l),qualified=True)
        assert equal(c,dict(source=source,artifact=artifact,qualification=q))
        assert equal(expected[i],dict(staged=source|artifact,combined=source|artifact|q))
    assert (P/'amendment2/evidence/resume.exit').read_text().strip()=='1'
    assert (P/'amendment2/evidence/incumbent-stage.xsh.check.exit').read_text().strip()=='2'
def limits():
    resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE,(1024**2,1024**2))
def run(label,argv,forced=False):
    free=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
    assert free>=1024**2
    assert sum(x.stat().st_size for x in R.rglob('*') if x.is_file())<16*1024**2
    env={'PATH':'/usr/bin:/bin','HOME':str(W/'home'),'TMPDIR':str(W/'tmp'),'LC_ALL':'C.UTF-8','XSH_PREPARED_CACHE':'off','GIT_TERMINAL_PROMPT':'0','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null'}
    if forced:env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    out=E/(label+'.stdout');err=E/(label+'.stderr');exit=E/(label+'.exit')
    with out.open('xb') as of,err.open('xb') as ef:
        try:q=subprocess.run([str(a) for a in argv],cwd=W,env=env,stdout=of,stderr=ef,timeout=30,preexec_fn=limits)
        except subprocess.TimeoutExpired:
            exit.write_text('timeout\n');raise
    exit.write_text(str(q.returncode)+'\n')
    stdout=out.read_bytes();stderr=err.read_bytes()
    print(label,q.returncode,sha(stdout),sha(stderr),flush=True)
    return q.returncode,stdout,stderr
def main():
    verify()
    E.mkdir();W.mkdir();(W/'home').mkdir();(W/'tmp').mkdir()
    for name in ('xsh','xsht'):
        rc,o,s=run(name+'.version',[P/'product'/name,'--version'])
        assert rc==0 and b'1e120b4f4ded33c6279bcdfa881cb00241e5298c' in o+s
    expected=load(F/'expected.json');results=[]
    for name in ('incumbent-stage','incumbent-one-sided-stage'):
        src=F/(name+'.xsh')
        rc,o,s=run(name+'.check',[P/'product/xsht','check','--format','json',src])
        if rc==2:
            results.append(dict(name=name,checker_rc=rc,admitted=False,executed=False,disposition='checker-held'))
            continue
        if rc!=0:raise RuntimeError(f'operational checker failure {name}: {rc}')
        if o or not re.fullmatch(rb'xsht check: [^\n]+\n',s):
            results.append(dict(name=name,checker_rc=rc,admitted=False,executed=False,disposition='checker-observer-held'))
            continue
        arms=[];raw=[]
        for route in ('default','forced'):
            rc,o,s=run(name+'.'+route,[P/'product/xsh',src,'--',F/'cases.json'],route=='forced')
            if rc<0:raise RuntimeError(f'operational runtime signal {name}: {rc}')
            try:
                records=[decode(line) for line in o.splitlines()]
                exact=equal(records,expected)
            except (ValueError,UnicodeError):exact=False
            arms.append(dict(route=route,rc=rc,stdout_sha=sha(o),stderr_sha=sha(s),typed_exact=exact,qualified=rc==0 and not s and exact))
            raw.append(o)
        passed=all(a['qualified'] for a in arms) and raw[0]==raw[1]
        results.append(dict(name=name,checker_rc=0,admitted=True,executed=True,arms=arms,route_bytes_equal=raw[0]==raw[1],disposition='qualified' if passed else 'runtime-held'))
    (E/'outcomes.json').write_text(json.dumps(results,indent=2)+'\n')
    return 0 if all(r['disposition']=='qualified' for r in results) else 1
if __name__=='__main__':raise SystemExit(main())
