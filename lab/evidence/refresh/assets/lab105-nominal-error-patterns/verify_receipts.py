from pathlib import Path
import json,hashlib
a=Path(__file__).resolve().parent
old=a/'receipts'; new=a/'corrected-receipts'
controls=json.loads((a/'fixtures/checks.json').read_text())+[dict(name='runtime',expected=0,required='')]
before={r['name']:r for r in json.loads((old/'check-summary.json').read_text())}
after={r['name']:r for r in json.loads((new/'check-summary.json').read_text())}
prefix=b'##! Owned nominal collision test module.\n\n## Distinct failure family.\n'
for f in (a/'fixtures').iterdir():
    assert (a/'corrected-fixtures'/f.name).read_bytes()==(prefix if f.name in ('alpha.xsh','beta.xsh') else b'')+f.read_bytes(),f
for control in controls:
    name=control['name']
    assert before[name]['actual']==2 and after[name]['actual']==control['expected'],name
    def diagnostics(root):
        return [json.loads(line) for line in (root/(name+'.check.stdout')).read_text().splitlines()]
    first=diagnostics(old); second=diagnostics(new)
    removed=[d for d in first if d['file'] in ('alpha.xsh','beta.xsh')]
    assert sorted((d['file'],d['code']) for d in removed)==[(f,c) for f in ('alpha.xsh','beta.xsh') for c in ('check.missing-module-doc','check.missing-public-doc')],name
    assert second==[d for d in first if d not in removed],name
    if control['required']: assert any(d['code']==control['required'] for d in second),name
    else:
        assert not second and (new/(name+'.check.stderr')).read_text().startswith('xsht check: 1 file in '),name
    print(name,after[name]['actual'],','.join(d['code'] for d in second) or 'no diagnostics')
runtime=json.loads((new/'runtime-summary.json').read_text())
assert len(runtime)==2
for row in runtime:
    assert row['status']==0 and row['exact_match']
    stdout=(new/(row['mode']+'.runtime.stdout')).read_bytes()
    stderr=(new/(row['mode']+'.runtime.stderr')).read_bytes()
    assert stdout==(a/'fixtures/runtime.expected').read_bytes() and not stderr
    assert hashlib.sha256(stdout).hexdigest()==row['stdout_sha256']
    assert hashlib.sha256(stderr).hexdigest()==row['stderr_sha256']
assert (old/'model.status').read_text()=='0\n'
assert not (old/'model.stderr').read_bytes()
model=(old/'model.stdout').read_text().splitlines()
assert len(model)==20 and model[-5:]==[
'subset soundness controls=6144',
'first-arm order controls=10080',
'mutant bare-name rejected by union-missing-same-named-sibling',
'mutant ignore-guard rejected by family-guard',
'mutant ignore-payload rejected by family-literal']
print('verified 24 exact prereg checks, 2 exact runtime outputs, 15+6144+10080 model controls, three mutants')
