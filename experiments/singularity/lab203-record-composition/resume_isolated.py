#!/usr/bin/env python3
"""One last approved add-only isolation of downstream projections from an
already checker-refused generic call. Both prior attempts immutable; no
result is reclassified. Resume unchanged approved gates only on isolated pass.
"""
import pathlib,json,re,hashlib
import run_actual as a
import resume_actual as prev
R=pathlib.Path(__file__).resolve().parent;A=R/'amendment2';E=A/'evidence';W=A/'actual-work';C=R/'amendment/actual-controls'
sha=lambda b:hashlib.sha256(b).hexdigest()

def verify():
    prev.verify()
    for ln in (A/'INPUTS.sha256').read_text().splitlines():
        h,n=ln.split('  ',1);assert sha((R/n).read_bytes())==h,n
    for ln in (A/'prior-amendment-receipts.sha256').read_text().splitlines():
        h,n=ln.split('  ',1);assert sha((R/n).read_bytes())==h,n
    old=(C/'two-independent-generic.xsh').read_text()
    new=(A/'two-independent-generic-isolated.xsh').read_text()
    assert new==old.replace('let result = compose','let _ = compose').split('print $result.source_revision')[0]
    assert new.count('\n')==2

def retained(c):
    if c['id']=='literal-overlap-final-type':return prev.prior_positive(c)
    source=R/'amendment/evidence';p=source/('ordinary-'+c['id']+'.check');rc=int(pathlib.Path(str(p)+'.exit').read_text());stdout=pathlib.Path(str(p)+'.stdout').read_bytes();stderr=pathlib.Path(str(p)+'.stderr').read_bytes()
    if c['check']:
        assert rc==2 and any(code.encode() in stdout+stderr for code in c['check'])
        observed=sorted(set(re.findall(r'check\.[a-z0-9-]+',(stdout+stderr).decode())))
        if c['id']=='literal-disjoint':assert observed==['check.spread-hides-field']
        return dict(id=c['id'],checked=False,rc=rc,observed_codes=observed,executed=False,retained_amendment1=True)
    assert rc==0 and not stdout and re.fullmatch(rb'xsht check: [^\n]+\n',stderr)
    arms=[]
    for route in ('default','forced'):
        p=source/('ordinary-'+c['id']+'.'+route);q=pathlib.Path(str(p)+'.stdout').read_bytes();err=pathlib.Path(str(p)+'.stderr').read_bytes();r=int(pathlib.Path(str(p)+'.exit').read_text())
        assert r==c['status'] and q==c['stdout'].encode()
        if c['stderr']:assert c['stderr'].encode() in err
        else:assert not err
        arms.append(dict(route=route,rc=r,stdout_sha=sha(q),stderr_sha=sha(err),retained_amendment1=True))
    return dict(id=c['id'],checked=True,executed=True,arms=arms,retained_amendment1=True)

def ordinary_resume():
    rows=json.loads((C/'cases.json').read_bytes());out=[];isolated=False
    for c in rows:
        if c['id']=='two-independent-generic':
            q=a.check('ordinary-two-independent-generic-isolated.check',A/'two-independent-generic-isolated.xsh',expected_codes=['check.spread-not-record'])
            codes=sorted(set(re.findall(r'check\.[a-z0-9-]+',(q.stdout+q.stderr).decode())))
            assert codes==['check.spread-not-record'],codes
            out.append(dict(id=c['id'],superseding_isolated_witness=True,prior_strict_failure_retained=True,checked=False,executed=False,rc=q.returncode,observed_codes=codes));isolated=True;continue
        if not isolated:out.append(retained(c));continue
        f=C/c['file'];q=a.check('ordinary-'+c['id']+'.check',f,expected_codes=c['check'])
        if c['check']:
            observed=sorted(set(re.findall(r'check\.[a-z0-9-]+',(q.stdout+q.stderr).decode())))
            out.append(dict(id=c['id'],checked=False,rc=q.returncode,observed_codes=observed,executed=False));continue
        arms=[]
        for route in ('default','forced'):
            q=a.run('ordinary-'+c['id']+'.'+route,[a.P/'xsh',f],route=route,expect=c['status'])
            assert q.stdout==c['stdout'].encode(),(c['id'],q.stdout)
            if c['stderr']:assert c['stderr'].encode() in q.stderr
            else:assert not q.stderr
            arms.append(dict(route=route,rc=q.returncode,stdout_sha=sha(q.stdout),stderr_sha=sha(q.stderr)))
        out.append(dict(id=c['id'],checked=True,executed=True,arms=arms))
    assert isolated and len(out)==len(rows);(E/'ordinary.json').write_text(json.dumps(out,indent=2)+'\n')

def main():
    verify();assert not W.exists();W.mkdir();(W/'home').mkdir();(W/'tmp').mkdir();a.W=W;a.E=E
    ordinary_resume();code=a.module_inputs();a.manifest_gate(code);fixture,repo,revisions=a.create_repo();staged=a.stage_gate(fixture,repo,revisions);ci=a.ci_gate(code,revisions);a.composition_gate(code,staged,ci)
if __name__=='__main__':main()
