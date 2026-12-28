"""Prospective larger-host checker/runtime/Full gate. NOT executed in LAB185.
Requires already built revision-bound matched baseline/candidate verification
binary pairs; no installs, network/model or product writes. Owner records
source/toolchain build provenance plus exact four binary SHA-256 externally.
"""
from pathlib import Path
import argparse, hashlib, json, os, subprocess
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
for mode in ('baseline','candidate'):
    for name in ('xsh','xsht'):p.add_argument('--'+mode+'-'+name,type=Path,required=True)
p.add_argument('--sha256-manifest',type=Path,required=True,help='JSON {baseline:{xsh:sha,xsht:sha},candidate:{xsh:sha,xsht:sha}} pinned before run')
p.add_argument('--receipts',type=Path,required=True)
a=p.parse_args();out=a.receipts.resolve();assert not out.exists(),'new private receipts directory required';out.mkdir(mode=0o700,parents=True)
expected_hashes=json.loads(a.sha256_manifest.read_text());tools={}
for mode in ('baseline','candidate'):
    tools[mode]={name:str(getattr(a,mode+'_'+name).resolve()) for name in ('xsh','xsht')}
    for name,path in tools[mode].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==expected_hashes[mode][name],(mode,name)
(out/'tool-identities.json').write_text(json.dumps(expected_hashes,indent=2)+'\n')
rows={}
def env(fixtures,cache='off',forced=False,receipt=None):
    e={k:v for k,v in os.environ.items() if not k.startswith('XSH_')};e.update(XSH_MODULE_PATH=str(fixtures),XSH_PREPARED_CACHE=str(cache),XSH_PREPARED_CACHE_VERIFY='1')
    if forced:e['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    if receipt:e['XSH_PREPARED_CACHE_RECEIPT']=str(receipt)
    return e
def invoke(key,cmd,fixtures,e):
    z=subprocess.run(cmd,cwd=fixtures,env=e,capture_output=True,timeout=90)
    (out/(key+'.stdout')).write_bytes(z.stdout);(out/(key+'.stderr')).write_bytes(z.stderr);(out/(key+'.status')).write_text(str(z.returncode)+'\n');return z
fixture_sets=[('fixtures',json.loads((root/'fixtures/checks.json').read_text())),('branch-fixtures',json.loads((root/'branch-fixtures/checks.json').read_text())),('alternative-fixtures',json.loads((root/'alternative-fixtures/checks.json').read_text())),('prospective-fixtures',json.loads((root/'prospective-fixtures/checks.json').read_text()))]
original_cases={r['file']:r for r in fixture_sets[0][1]}
fixture_sets.append(('corrected-fixtures',[original_cases[name] for name in ('guarded-beta-shared.xsh','duplicate-field.xsh')]))
for mode in ('baseline','candidate'):
    for group,cases in fixture_sets:
        fixtures=root/group
        for case in cases:
            name=case['file'];key=f'{mode}-{group}-{name}'
            z=invoke(key,[tools[mode]['xsht'],'check','--format','json',name],fixtures,env(fixtures));ds=[json.loads(line) for line in z.stdout.splitlines()];errors=[d for d in ds if d['severity']=='error'];want=case['incumbent' if mode=='baseline' else 'candidate']
            assert z.returncode==want,(key,want,z.returncode)
            if want==0:assert not errors,key
            if mode=='baseline' and case['candidate']==0:assert any(d['code']=='check.pattern-type' for d in errors),key
            rows[key]={'status':z.returncode,'diagnostics':ds}
def errors(group,name,mode='candidate'):
    return [d for d in rows[f'{mode}-{group}-{name}.xsh']['diagnostics'] if d['severity']=='error']
def require(group,name,code,fragment=None):
    assert any(d['code']==code and (fragment is None or fragment in d['message']) for d in errors(group,name)),(group,name,code,fragment)
# Exact missing canonical pair: same bare spelling cannot cover the sibling family.
for group,name,code,missing in [('fixtures','missing-beta-shared','check.match-value-exhaustive','beta.Fault.Shared'),('fixtures','duplicate-alpha-shared','check.match-value-exhaustive','beta.Fault.Shared'),('corrected-fixtures','guarded-beta-shared','check.match-value-exhaustive','beta.Fault.Shared'),('fixtures','partial-alpha-payload','check.match-value-exhaustive','alpha.Fault.Shared'),('prospective-fixtures','statement-missing','check.non-exhaustive-match','beta.Fault.Shared')]:
    require(group,name,code,missing)
    assert not any(d['code']=='check.pattern-type' for d in errors(group,name)),(group,name,'must reach coverage rather than unsupported union')
for group,name,code in [('fixtures','foreign-family','check.pattern-type'),('fixtures','alias-map-shadow','check.pattern-type'),('fixtures','mixed-union','check.pattern-type'),('fixtures','qualified-test-syntax','check.pattern-type'),('fixtures','open-no-else','check.match-value-exhaustive'),('corrected-fixtures','duplicate-field','check.pattern-field'),('fixtures','wrong-field','check.pattern-field'),('alternative-fixtures','incompatible-alternative-bindings','check.pattern-alternative-binding'),('alternative-fixtures','duplicate-payload-binding','check.pattern-binding'),('branch-fixtures','if-let-no-true-narrowing','check.type-mismatch'),('branch-fixtures','if-let-no-false-subtraction','check.type-mismatch')]:require(group,name,code)
for name in ('if-let-no-true-narrowing','if-let-no-false-subtraction'):
    assert not any(d['code']=='check.pattern-type' for d in errors('branch-fixtures',name)),name
# Unchanged syntax/open/mixed/out-of-bound path diagnostics must remain identical.
for name in ('alias-map-shadow','mixed-union','qualified-test-syntax','open-with-else','open-no-else','inferred-shorthand'):
    assert rows[f'baseline-fixtures-{name}.xsh']['diagnostics']==rows[f'candidate-fixtures-{name}.xsh']['diagnostics'],name
# Only check-successful, frozen own pure runtime programs are executed.
for mode,group,name,golden in [('baseline','fixtures','nested-runtime','expected-runtime.txt'),('candidate','fixtures','nested-runtime','expected-runtime.txt'),('candidate','fixtures','direct-runtime','expected-runtime.txt'),('candidate','branch-fixtures','if-let-payload','expected-if-let.txt'),('candidate','branch-fixtures','early-return-match','expected-early-return.txt')]:
    fixtures=root/group;assert rows[f'{mode}-{group}-{name}.xsh']['status']==0
    for forced in (False,True):
        route='forced' if forced else 'normal';key=f'{mode}-{name}-{route}-off';z=invoke(key,[tools[mode]['xsh'],name+'.xsh'],fixtures,env(fixtures,forced=forced));assert z.returncode==0 and z.stdout==(fixtures/golden).read_bytes() and not z.stderr,key
# Candidate real cold/warm Full verification, never Trust/proof shortcut or
# mistaking a fallback miss for a verified cache hit. Separate route caches.
for name,group,golden in [('direct-runtime','fixtures','expected-runtime.txt'),('if-let-payload','branch-fixtures','expected-if-let.txt'),('early-return-match','branch-fixtures','expected-early-return.txt')]:
    fixtures=root/group
    for forced in (False,True):
        route='forced' if forced else 'normal';cache=out/f'cache-{name}-{route}'
        for phase in ('cold','warm'):
            key=f'candidate-{name}-{route}-{phase}';receipt=out/(key+'.cache-receipt');z=invoke(key,[tools['candidate']['xsh'],name+'.xsh'],fixtures,env(fixtures,cache=cache,forced=forced,receipt=receipt));assert z.returncode==0 and z.stdout==(fixtures/golden).read_bytes() and not z.stderr,key
            rr=[json.loads(line) for line in receipt.read_text().splitlines()];assert len(rr)==1,key;rr=rr[0]
            if phase=='cold':assert rr['entry']['lookup']=='miss' and rr['entry']['store']=='stored',key
            else:assert rr['entry']['lookup']=='hit' and rr['entry']['store']=='none' and rr['phases']['full']['count']>=1 and rr['phases']['proof']['count']==0,key
(out/'checker-results.json').write_text(json.dumps(rows,indent=2)+'\n')
print('PASS owned checker/runtime and actual Full receipts; malformed prepared IR and complete project gates still mandatory.')
