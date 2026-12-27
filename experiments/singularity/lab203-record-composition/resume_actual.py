#!/usr/bin/env python3
"""Approved add-only syntax correction and resume; frozen actual controller
functions and original manifest/evidence untouched. No new runtime scope.
"""
import pathlib,hashlib,json,re
import run_actual as a
R=pathlib.Path(__file__).resolve().parent;A=R/'amendment';C=A/'actual-controls';E=A/'evidence';W=A/'actual-work'
sha=lambda b:hashlib.sha256(b).hexdigest()

def verify():
    a.verify()
    for ln in (A/'INPUTS.sha256').read_text().splitlines():
        h,n=ln.split('  ',1);assert sha((R/n).read_bytes())==h,n
    for ln in (A/'original-receipts.sha256').read_text().splitlines():
        h,n=ln.split('  ',1);assert sha((R/n).read_bytes())==h,n
    assert (C/'cases.json').read_bytes()==(R/'actual-controls/cases.json').read_bytes()
    changed={'effects-failure','effects-right-wins','null-present-override','one-row-inferred-rest','tool-cache-one-sided-pin','literal-overlap-same-type','literal-disjoint','two-independent-generic'}
    seen=set()
    for f in (R/'actual-controls').glob('*.xsh'):
        before=f.read_text();after=(C/f.name).read_text()
        if before==after:continue
        seen.add(f.stem)
        if f.stem=='literal-disjoint':assert after==before.replace('print result.a + result.b','print (result.a + result.b)')
        else:
            expected,n=re.subn(r'(?m)^print ([A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*)$',r'print $\1',before)
            assert n>0 and after==expected
    assert seen==changed

def prior_positive(c):
    old=R/'evidence';prefix='ordinary-'+c['id']
    assert (old/(prefix+'.check.exit')).read_text()=='0\n' and not (old/(prefix+'.check.stdout')).read_bytes()
    arms=[]
    for route in ('default','forced'):
        q=old/(prefix+'.'+route+'.stdout');err=old/(prefix+'.'+route+'.stderr')
        assert (old/(prefix+'.'+route+'.exit')).read_text()=='0\n' and q.read_bytes()==c['stdout'].encode() and not err.read_bytes()
        arms.append(dict(route=route,rc=0,stdout_sha=sha(q.read_bytes()),stderr_sha=sha(err.read_bytes()),retained_original=True))
    print('retained original positive',c['id'],flush=True)
    return dict(id=c['id'],checked=True,executed=True,arms=arms,retained_original=True)

def ordinary_resume():
    rows=json.loads((C/'cases.json').read_bytes());out=[]
    for c in rows:
        if c['id']=='literal-overlap-final-type':out.append(prior_positive(c));continue
        f=C/c['file'];q=a.check('ordinary-'+c['id']+'.check',f,expected_codes=c['check'])
        if c['check']:
            observed=sorted(set(re.findall(r'check\.[a-z0-9-]+',(q.stdout+q.stderr).decode())))
            if c['id'] in ('literal-disjoint','two-independent-generic'):
                assert observed and set(observed)<=set(c['check']),(c['id'],observed,c['check'])
            out.append(dict(id=c['id'],checked=False,rc=q.returncode,observed_codes=observed,executed=False));continue
        arms=[]
        for route in ('default','forced'):
            q=a.run('ordinary-'+c['id']+'.'+route,[a.P/'xsh',f],route=route,expect=c['status'])
            assert q.stdout==c['stdout'].encode(),(c['id'],q.stdout)
            if c['stderr']:assert c['stderr'].encode() in q.stderr
            else:assert not q.stderr
            arms.append(dict(route=route,rc=q.returncode,stdout_sha=sha(q.stdout),stderr_sha=sha(q.stderr)))
        out.append(dict(id=c['id'],checked=True,executed=True,arms=arms))
    (E/'ordinary.json').write_text(json.dumps(out,indent=2)+'\n')

def main():
    verify();assert not W.exists();W.mkdir();(W/'home').mkdir();(W/'tmp').mkdir();a.W=W;a.E=E
    # Original pinned product versions were checked and retained. Do not rerun.
    for n in ('xsh','xsht'):
        prefix=R/'evidence'/f'{n}.version';assert (prefix.with_suffix('.version.exit')).read_text()=='0\n' and a.PIN.encode() in (prefix.with_suffix('.version.stdout')).read_bytes()
    ordinary_resume()
    code=a.module_inputs();a.manifest_gate(code);fixture,repo,revisions=a.create_repo();staged=a.stage_gate(fixture,repo,revisions);ci=a.ci_gate(code,revisions);a.composition_gate(code,staged,ci)
if __name__=='__main__':main()
