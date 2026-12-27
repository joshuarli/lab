#!/usr/bin/env python3
"""Actual immutable donor replay in owned local fixture only. No release,
network request, deployment, shared source, or model-generated code execution.
"""
import pathlib as p,hashlib,json,subprocess as sp,os,resource,time,re,shutil,sys
import model as m,actual_oracle as independent,promotion
R=p.Path(__file__).resolve().parent;P=R/'product';F=R/'frozen';E=R/'evidence';W=R/'actual-work';S=R/'source/buildlib'
PIN='1e120b4f4ded33c6279bcdfa881cb00241e5298c'
sha=lambda x:hashlib.sha256(x).hexdigest()

def compare(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,dict):return set(a)==set(b) and all(compare(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(compare(x,y) for x,y in zip(a,b))
    return a==b

def verify():
    assert sha((P/'xsh').read_bytes())=='d1f1127e573f18a03a74adcb113183d681f888260be65e16df3b9751e38e9b65'
    assert sha((P/'xsht').read_bytes())=='35bcf804651ef11dc349eb30c8fa6714114c7055e80d8184e0312b8e3ed43231'
    for ln in (R/'INPUTS.sha256').read_text().splitlines():
        digest,path=ln.split('  ',1);assert sha((R/path).read_bytes())==digest,path
    for f in json.loads((R/'source/source-manifest.json').read_bytes()):
        path=R/'source'/f['local'];assert sha(path.read_bytes())==f['sha256']
        assert sp.check_output(['git','hash-object',path],text=True).strip()==f['remoteGit']

def limit():resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
def base_env(route='default'):
    env={'PATH':'/usr/bin:/bin','HOME':str(W/'home'),'TMPDIR':str(W/'tmp'),'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0','XSH_PREPARED_CACHE':'off','LC_ALL':'C.UTF-8'}
    if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    return env

def run(name,argv,cwd=None,route='default',expect=None,env_extra=None):
    mem=int(next(x.split()[1] for x in p.Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')));assert mem>=1024**2
    assert sum(x.stat().st_size for x in R.rglob('*') if x.is_file())<250*1024**2
    env=base_env(route);env.update(env_extra or {})
    q=sp.run([str(x) for x in argv],cwd=cwd or W,env=env,timeout=60,capture_output=True,preexec_fn=limit)
    for ext,data in [('stdout',q.stdout),('stderr',q.stderr),('exit',(str(q.returncode)+'\n').encode())]:
        out=E/(name+'.'+ext);assert not out.exists(),out;out.write_bytes(data)
    print(name,q.returncode,sha(q.stdout),sha(q.stderr),flush=True)
    if expect is not None:assert q.returncode==expect,(name,q.returncode,q.stdout,q.stderr)
    return q

def check(name,file,cwd=None,expected_codes=()):
    result=run(name,[P/'xsht','check','--format','json',file],cwd,expect=2 if expected_codes else 0)
    if expected_codes:assert any(code.encode() in result.stdout+result.stderr for code in expected_codes),(name,result.stdout,result.stderr)
    else:assert not result.stdout and re.fullmatch(rb'xsht check: [^\n]+\n',result.stderr),(name,result.stdout,result.stderr)
    return result

def ordinary():
    rows=json.loads((R/'actual-controls/cases.json').read_bytes());out=[]
    for c in rows:
        file=R/'actual-controls'/c['file'];q=check('ordinary-'+c['id']+'.check',file,expected_codes=c['check'])
        if c['check']:
            out.append({'id':c['id'],'checked':False,'rc':q.returncode,'observed_codes':sorted(set(re.findall(r'check\.[a-z0-9-]+',(q.stdout+q.stderr).decode()))),'executed':False});continue
        arms=[]
        for route in ('default','forced'):
            q=run('ordinary-'+c['id']+'.'+route,[P/'xsh',file],route=route,expect=c['status'])
            assert q.stdout==c['stdout'].encode(),(c['id'],q.stdout)
            if c['stderr']:assert c['stderr'].encode() in q.stderr
            else:assert not q.stderr
            arms.append(dict(route=route,rc=q.returncode,stdout_sha=sha(q.stdout),stderr_sha=sha(q.stderr)))
        out.append(dict(id=c['id'],checked=True,executed=True,arms=arms))
    (E/'ordinary.json').write_text(json.dumps(out,indent=2)+'\n')

def module_inputs():
    code=W/'modules';code.mkdir()
    for name in ['release_assets.xsh','release_gate.xsh','hashing.xsh','lock_text.xsh','python_json.xsh','targets.xsh','image_bytes.xsh']:
        shutil.copyfile(S/name,code/name)
    for name in ('manifest_runner.xsh','ci_runner.xsh','incumbent-stage.xsh','incumbent-one-sided-stage.xsh'):
        shutil.copyfile(F/name,code/name)
    return code

def manifest_gate(code):
    f=F/'manifest-cases.json';cases=json.loads(f.read_bytes());check('manifest.check',code/'manifest_runner.xsh',code)
    outs=[]
    for route in ('default','forced'):
        q=run('manifest.'+route,[P/'xsh',code/'manifest_runner.xsh','--',f],code,route,expect=0);assert not q.stderr
        got=list(map(json.loads,q.stdout.splitlines()));assert len(got)==len(cases)
        for c,a in zip(cases,got):
            expected=independent.canonical_manifest(c);assert a['id']==c['id']
            if expected is None:assert a['ok'] is False and 'redefine required fields' in a['error']
            else:assert a['ok'] is True and a['text']==expected,(c['id'],a,expected)
        outs.append(q.stdout)
    assert outs[0]==outs[1]

def create_repo():
    fixture=json.loads((F/'git-fixture.json').read_bytes());repo=W/'fixture-repo';repo.mkdir();(repo/'scripts').mkdir();(repo/'bootstrap').mkdir();(repo/'src/buildlib/xsh').mkdir(parents=True)
    for name in ('package_xsh.xsh','stage_xsh_release.xsh'):shutil.copyfile(S/name,repo/'scripts'/name)
    lock=repo/'bootstrap/xsh-runtime.lock';lock.write_text('\n'.join(fixture['runtime_rows'])+'\n')
    module=repo/'src/buildlib/xsh'/fixture['module_name']
    run('git-init',['git','init','-q','--object-format=sha1'],repo,expect=0)
    revisions=[]
    for i,key in enumerate(('first','second')):
        body=fixture[key].encode();module.write_bytes(body)
        run(f'git-add-{i}',['git','add','--all'],repo,expect=0)
        env={'GIT_AUTHOR_NAME':'Fixture','GIT_AUTHOR_EMAIL':'fixture@example.invalid','GIT_COMMITTER_NAME':'Fixture','GIT_COMMITTER_EMAIL':'fixture@example.invalid','GIT_AUTHOR_DATE':fixture['git_dates'][i],'GIT_COMMITTER_DATE':fixture['git_dates'][i]}
        run(f'git-commit-{i}',['git','-c','commit.gpgsign=false','commit','-qm',fixture['messages'][i]],repo,expect=0,env_extra=env)
        rev=run(f'git-revision-{i}',['git','rev-parse','HEAD'],repo,expect=0).stdout.decode().strip()
        obj=run(f'git-object-{i}',['git','cat-file','commit',rev],repo,expect=0).stdout;assert independent.git_commit_identity(obj)==rev
        actual=run(f'git-module-{i}',['git','show',rev+':src/buildlib/xsh/'+fixture['module_name']],repo,expect=0).stdout;assert actual==body
        revisions.append((rev,body))
    module.write_text(fixture['dirty']);assert fixture['dirty'].encode()!=revisions[0][1] and fixture['dirty'].encode()!=revisions[1][1]
    return fixture,repo,revisions

def stage_gate(fixture,repo,revisions):
    staged=[]
    for i,(revision,committed) in enumerate(revisions):
        arms=[]
        for route in ('default','forced'):
            stage=W/f'stage-{i}-{route}';assert not stage.exists()
            q=run(f'stage-{i}.{route}',[P/'xsh',repo/'scripts/stage_xsh_release.xsh','--',revision,stage],repo,route,expect=0);assert not q.stdout and not q.stderr
            arms.append(independent.verify_stage(stage,revision,fixture,committed))
            # Same commit to pre-existing output is refused without replacing.
            if route=='default':
                prior={str(x.relative_to(stage)):sha(x.read_bytes()) for x in stage.rglob('*') if x.is_file()}
                q=run(f'stage-{i}.occupied',[P/'xsh',repo/'scripts/stage_xsh_release.xsh','--',revision,stage],repo,expect=1);assert b'output already exists' in q.stderr
                assert prior=={str(x.relative_to(stage)):sha(x.read_bytes()) for x in stage.rglob('*') if x.is_file()}
        assert arms[0]==arms[1];staged.append(arms[0])
    assert staged[0][0]['source_revision']!=staged[1][0]['source_revision'] and staged[0][0]['archive_sha256']!=staged[1][0]['archive_sha256']
    bad=W/'bad-stage';q=run('stage-invalid-revision',[P/'xsh',repo/'scripts/stage_xsh_release.xsh','--','abc',bad],repo,expect=1);assert b'source revision must be a full commit SHA' in q.stderr and not bad.exists()
    (E/'stage-observations.json').write_text(json.dumps([dict(receipt=x[0],independent_artifact=x[1]) for x in staged],indent=2)+'\n')
    return staged

def ci_gate(code,revisions):
    cases=[];expected={}
    for i,(rev,_) in enumerate(revisions):
        other=revisions[1-i][0]
        for n,run_sha,status,conclusion,include,tag_exists,ok,eligible,reason_prefix in [
          ('green',rev,'completed','success',True,False,True,True,'required CI is green at'),
          ('wrong-revision',other,'completed','success',True,False,True,False,'waiting for required CI at'),
          ('pending',rev,'in_progress',None,True,False,True,False,'waiting for required CI at'),
          ('missing',rev,'completed','success',False,False,True,False,'waiting for required CI at'),
          ('red',rev,'completed','failure',True,False,False,False,'.github/workflows/test.yml did not pass at'),
          ('tag-exists',rev,'completed','success',True,True,True,False,'release-'+rev+' already exists')]:
            id=f'{i}-{n}';cases.append(dict(id=id,revision=rev,run_sha=run_sha,status=status,conclusion=conclusion,include=include,tag_exists=tag_exists));expected[id]=(rev,ok,eligible,reason_prefix)
    file=W/'ci-cases.json';file.write_text(json.dumps(cases,indent=2)+'\n');check('ci.check',code/'ci_runner.xsh',code)
    arms=[]
    for route in ('default','forced'):
        q=run('ci.'+route,[P/'xsh',code/'ci_runner.xsh','--',file],code,route,expect=0);assert not q.stderr
        got=list(map(json.loads,q.stdout.splitlines()));assert len(got)==len(cases)
        for a,c in zip(got,cases):
            rev,ok,eligible,prefix=expected[c['id']];assert a['id']==c['id'] and a['revision']==rev and a['ok'] is ok and a['eligible'] is eligible and a['reason'].startswith(prefix),(a,c)
        arms.append(q.stdout)
    assert arms[0]==arms[1];return {x['id']:x for x in map(json.loads,arms[0].splitlines())}

def composition_gate(code,staged,ci):
    funcs,schemes=m.load();inc=[];out=[]
    for i,(receipt,observer,archive,lock) in enumerate(staged):
        rev=receipt['source_revision'];args=[receipt[k] for k in ('source_revision','release_tag','archive_url','archive_bytes','archive_sha256','library_lock_sha256')]
        t,built=m.checked_call(funcs,schemes,'stage_row',args);assert compare(built,receipt)
        qt,qualified=m.checked_call(funcs,schemes,'qualify_row',[rev,receipt['archive_sha256'],receipt['library_lock_sha256']])
        combined_type,combined=m.checked_call(funcs,schemes,'attach',[built,qualified]);assert compare(combined,dict(receipt,**qualified))
        ts,observed=m.checked_call(funcs,schemes,'stage_observer',[built]);assert compare(observed,{'revision':rev,'size':len(archive),'checksum':sha(archive),'state':'staged-only'})
        source={k:receipt[k] for k in ('source_revision','release_tag','archive_url','state')};artifact={k:receipt[k] for k in ('archive_bytes','archive_sha256','library_lock_sha256')};inc.append(dict(source=source,artifact=artifact,qualification=qualified))
        good_ci=ci[f'{i}-green'];other_rev=staged[1-i][0]['source_revision'];other_ci=ci[f'{1-i}-green']
        changed=bytes([archive[0]^1])+archive[1:];changed_lock=bytes([lock[0]^1])+lock[1:];assert len(changed)==len(archive) and len(changed_lock)==len(lock)
        negatives=[
          ('unqualified',built,archive,lock,rev,observer,good_ci,'missing-or-bad-qualified-shape'),
          ('forged-qualified-no-observer',combined,archive,lock,rev,None,good_ci,'no-independent-artifact-check'),
          ('forged-qualified-no-ci',combined,archive,lock,rev,observer,None,'no-independent-ci-check'),
          ('wrong-staged-revision',dict(combined,source_revision=other_rev),archive,lock,rev,observer,good_ci,'staged-fields-mismatch'),
          ('wrong-qualified-revision',dict(combined,qualified_revision=other_rev),archive,lock,rev,observer,good_ci,'receipt-binding-mismatch'),
          ('wrong-qualified-archive',dict(combined,qualified_archive_sha256='0'*64),archive,lock,rev,observer,good_ci,'receipt-binding-mismatch'),
          ('wrong-qualified-lock',dict(combined,qualified_lock_sha256='0'*64),archive,lock,rev,observer,good_ci,'receipt-binding-mismatch'),
          ('changed-archive-same-size',combined,changed,lock,rev,observer,good_ci,'artifact-observer-mismatch'),
          ('changed-archive-size',combined,archive+b'x',lock,rev,observer,good_ci,'artifact-observer-mismatch'),
          ('changed-lock-same-size',combined,archive,changed_lock,rev,observer,good_ci,'artifact-observer-mismatch'),
          ('wrong-expected-revision',combined,archive,lock,other_rev,observer,good_ci,'ci-mismatch'),
          ('wrong-ci-revision',combined,archive,lock,rev,observer,other_ci,'ci-mismatch'),
          ('red-ci',combined,archive,lock,rev,observer,ci[f'{i}-red'],'ci-mismatch'),
          ('pending-ci',combined,archive,lock,rev,observer,ci[f'{i}-pending'],'ci-mismatch'),
          ('existing-tag',combined,archive,lock,rev,observer,ci[f'{i}-tag-exists'],'ci-mismatch'),
          ('another-artifact',combined,staged[1-i][2],staged[1-i][3],rev,observer,good_ci,'artifact-observer-mismatch'),
          ('wrong-qualifier-type',dict(combined,qualified='true'),archive,lock,rev,observer,good_ci,'missing-or-bad-qualified-shape'),
          ('false-qualifier',dict(combined,qualified=False),archive,lock,rev,observer,good_ci,'not-staged-qualified'),
          ('wrong-stage-state',dict(combined,state='deployed'),archive,lock,rev,observer,good_ci,'not-staged-qualified'),
          ('wrong-size-type',dict(combined,archive_bytes=True),archive,lock,rev,observer,good_ci,'missing-or-bad-qualified-shape'),
          ('wrong-tag',dict(combined,release_tag='release-'+other_rev),archive,lock,rev,observer,good_ci,'staged-location-mismatch'),
          ('wrong-url',dict(combined,archive_url='https://example.invalid/other'),archive,lock,rev,observer,good_ci,'staged-location-mismatch'),
          ('stale-staged-digest',dict(combined,archive_sha256='0'*64),archive,lock,rev,observer,good_ci,'staged-fields-mismatch'),
          ('stale-staged-lock',dict(combined,library_lock_sha256='0'*64),archive,lock,rev,observer,good_ci,'staged-fields-mismatch'),
          ('stale-staged-size',dict(combined,archive_bytes=len(archive)+1),archive,lock,rev,observer,good_ci,'staged-fields-mismatch'),
        ]
        accept=promotion.eligible(combined,archive,lock,rev,observer,good_ci);assert accept==(True,'exact-owned-local-witness')
        out.append({'case':f'{i}-qualified','result':accept,'shape':m.serialize(combined_type)})
        for id,row,a,l,r,w,j,why in negatives:
            result=promotion.eligible(row,a,l,r,w,j);assert result==(False,why),(id,result,why);out.append({'case':f'{i}-{id}','result':result})
    assert len(out)==52
    (E/'typed-promotion.json').write_text(json.dumps(out,indent=2)+'\n')
    cases=W/'incumbent-cases.json';cases.write_text(json.dumps(inc,indent=2)+'\n')
    # Real pinned existing typed explicit constructor is the strongest proven
    # fallback. One-leading override alternative is also actually attempted;
    # its checker refusal, if any, is preserved as a separate bounded result.
    results=[]
    for name in ('incumbent-stage.xsh','incumbent-one-sided-stage.xsh'):
        q=run(name+'.check',[P/'xsht','check','--format','json',code/name],code)
        if q.returncode!=0:
            assert name=='incumbent-one-sided-stage.xsh' and q.returncode==2,(name,q.returncode,q.stdout,q.stderr)
            results.append(dict(name=name,admitted=False,executed=False));continue
        assert not q.stdout and re.fullmatch(rb'xsht check: [^\n]+\n',q.stderr)
        arms=[]
        for route in ('default','forced'):
            q=run(name+'.'+route,[P/'xsh',code/name,'--',cases],code,route,expect=0);assert not q.stderr
            actual=list(map(json.loads,q.stdout.splitlines()));assert len(actual)==len(inc)
            for witness,c in zip(actual,inc):
                staged_value=dict(c['source'],**c['artifact']);want=dict(staged=staged_value,combined=dict(staged_value,**c['qualification']));assert compare(witness,want)
            arms.append(q.stdout)
        assert arms[0]==arms[1];results.append(dict(name=name,admitted=True,executed=True,sha=sha(arms[0])))
    assert results[0]['admitted']
    (E/'incumbent.json').write_text(json.dumps(results,indent=2)+'\n')

def main():
    verify();assert not W.exists();W.mkdir();(W/'home').mkdir();(W/'tmp').mkdir()
    for n in ('xsh','xsht'):
        q=run(n+'.version',[P/n,'--version'],expect=0);assert PIN.encode() in q.stdout+q.stderr
    ordinary();code=module_inputs();manifest_gate(code);fixture,repo,revisions=create_repo();staged=stage_gate(fixture,repo,revisions);ci=ci_gate(code,revisions);composition_gate(code,staged,ci)
if __name__=='__main__':main()
