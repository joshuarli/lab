"""Metadata-only verifier; does not execute target code."""
from pathlib import Path
import hashlib, json, re, difflib
root=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
rows=json.loads((root/'receipts.json').read_text())
assert set(rows)=={'concat-original','concat-annotated','loop','scalar-hold'}
expected_sizes={'concat-original':11,'concat-annotated':35,'loop':24,'scalar-hold':11}
commands={}
for group,entries in rows.items():
    d=root/group
    for line in (d/'INPUTS.sha256').read_text().splitlines():
        h,n=line.split('  ',1)
        assert sha((d/n).read_bytes())==h,(group,n)
    if (d/'CONTROLLER.sha256').exists():
        h,n=(d/'CONTROLLER.sha256').read_text().strip().split('  ',1)
        assert sha((d/n).read_bytes())==h
    original=dict((n,h) for h,n in (line.split('  ',1) for line in (d/'RAW-RECEIPTS.sha256').read_text().splitlines()))
    assert len(entries)==len(original)==expected_sizes[group]
    lookup={e['path']:e for e in entries}; assert set(lookup)==set(original)
    for n,e in lookup.items():
        b=e['text'].encode()
        assert e['original_sha256']==original[n] and len(b)==e['normalized_bytes'] and sha(b)==e['normalized_sha256']
        if '${FIXTURE}' not in e['text'] and '${PIN}' not in e['text']:
            assert e['original_sha256']==e['normalized_sha256'] and e['original_bytes']==e['normalized_bytes']
        assert e['substitution_counts']=={alias:e['text'].count(alias) for alias in ('${FIXTURE}','${PIN}')}
        assert '/workspace/' not in e['text'] and '/home/agent/' not in e['text']
    commands[group]={}
    for n,e in lookup.items():
        if not n.startswith('evidence/') or not n.endswith('.json'):continue
        stem=n.removesuffix('.receipt.json') if n.endswith('.receipt.json') else n.removesuffix('.json')
        c=json.loads(e['text'])
        out,err=lookup[stem+'.stdout'],lookup[stem+'.stderr']
        assert c['stdout_sha256']==out['original_sha256'] and c['stderr_sha256']==err['original_sha256']
        assert c['env']['XSH_PREPARED_CACHE']=='off'
        force='forced' in stem
        assert (c['env'].get('XSH_INTERNAL_TEST_FORCE_FRAMES')=='1')==force
        commands[group][stem.split('/')[-1]]=(c.get('status',c.get('rc')),out['text'],err['text'])
    if group=='loop': assert (d/'controller.exit').read_text()=='0\n'
    else: assert lookup['controller.exit']['text']==('0\n' if group=='concat-annotated' else '1\n')
def check_good(command):
    rc,out,err=command
    assert rc==0 and out=='' and re.fullmatch(r'xsht check: [^\n]+\n',err)
def fault(command,msg,span):
    rc,out,err=command
    assert rc==3 and out=='' and msg in err and span in err
def held(group,n,code,count):
    rc,out,err=commands[group][n]; assert rc==2
    diags=[json.loads(line) for line in out.splitlines()]
    assert len(diags)==count and all(d['code']==code for d in diags)
    assert re.fullmatch(r'xsht check: [^\n]+\n',err)
held('concat-original','positive-check','check.type-mismatch',6)
held('scalar-hold','check','check.unknown-field',4)
for group in ('concat-original','concat-annotated','scalar-hold'):
    for n in ('xsh-version','xsht-version'):
        rc,out,err=commands[group][n]; assert rc==0 and '35e375a971999a07faafd7267932d69277ee4d91' in out and not err
for n in ('positive','left-fault','right-fault'):check_good(commands['concat-annotated'][n+'-check'])
for route in ('default','forced'):
    c=commands['concat-annotated']
    assert c['positive-'+route]==(0,(root/'concat-annotated/expected-positive.stdout').read_text(),'')
    fault(c['left-fault-'+route],'list index','3:3-3:10')
    assert 'division by zero' not in c['left-fault-'+route][2]
    fault(c['right-fault-'+route],'division by zero','5:42-5:47')
    l=commands['loop']
    for n in ('values','fault'):check_good(l[f'{n}.{route}.check'])
    assert l[f'values.{route}.run']==(0,'six loop checks passed\n','')
    fault(l[f'fault.{route}.run'],'division by zero','3:16-3:22')
assert sum(map(len,commands.values()))==25
assert [len(commands[g]) for g in ('concat-original','concat-annotated','loop','scalar-hold')]==[3,11,8,3]
a=root/'concat-original'; b=root/'concat-annotated'
assert ''.join(difflib.unified_diff((a/'positive.xsh').read_text().splitlines(True),(b/'positive.xsh').read_text().splitlines(True),fromfile='original/positive.xsh',tofile='annotated/positive.xsh'))==(b/'ANNOTATION.patch').read_text()
for n in ('left-fault.xsh','right-fault.xsh','expected-positive.stdout','run.py','TOOLCHAIN.sha256','PREREG.md'):
    assert (a/n).read_bytes()==(b/n).read_bytes()
pins=json.loads((root/'PINNED.json').read_text())
for g in ('concat-original','concat-annotated','scalar-hold'):
    for line in (root/g/'TOOLCHAIN.sha256').read_text().splitlines():
        h,n=line.split('  ',1)
        assert pins['35e375a9']['files_sha256'][Path(n).name]==h
print('PASS 81 manifested raw entries plus separate loop exit, 25 command receipts, two original holds, amended concat and loop ordinary controls')
