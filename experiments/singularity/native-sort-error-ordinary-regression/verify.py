"""Read-only receipt verification for already recorded ordinary references."""
from pathlib import Path
import hashlib
import json
import re

P = Path(__file__).resolve().parent
H = lambda b: hashlib.sha256(b).hexdigest()
INPUTS = {
    'sort': ('ba5d484d9776d8d6a21413923ce7d25d976252a55a9ff6e82284af920a6fd093',7),
    'error': ('41f040c278639c732763a9bcc3b330045b65723e4ead231c24835cbb5809877f',6),
    'intrinsic': ('c5a25703b9b8ec299e73925f766c7d19b4ed708a16f07f536c8948167de14107',4),
}
RAW = {
    'sort': ('529a2fe79c2f003d0968a60081f35d55be9fcc3ded10dfad7cc4801d44ebd36d',36),
    'error': ('349f0c30d1ead2fbcded61f43df1efbe3b7a9b5b9fba2683abed963aa6f204ae',12),
    'intrinsic': ('23d48955510b829d90c33ef35d3e7340ae892dae3d455b3fe6bd7bf5ca557ee2',15),
}
def manifest(b):
    d={}
    for l in b.decode().splitlines():
        h,n=l.split('  ',1)
        assert n not in d
        d[n]=h
    return d
def unique(pairs):
    d={}
    for k,v in pairs:
        assert k not in d
        d[k]=v
    return d
def dec(b):
    return json.loads(b,object_pairs_hook=unique)

assert H((P/'receipts.json').read_bytes())=='a2989dc3d57e28fcbc2040105689f8d03534158a1c903cc34c8d7c4b90ce5152'
rows=dec((P/'receipts.json').read_bytes())
assert len(rows)==20
group_rows={}
for row in rows:
    key=(row['group'],row['stem'])
    assert key not in group_rows
    group_rows[key]=row
checked=0
executed=0
for group,(ih,ic) in INPUTS.items():
    F=P/group
    im=(F/'INPUTS.sha256').read_bytes()
    assert H(im)==ih
    inputs=manifest(im)
    assert len(inputs)==ic and all(H((F/n).read_bytes())==h for n,h in inputs.items())
    raw=(F/'RAW-RECEIPTS.sha256').read_bytes()
    rh,rc=RAW[group]
    assert H(raw)==rh
    hashes=manifest(raw)
    assert len(hashes)==rc
    assert (F/'controller.exit').read_bytes()==b'0\n' and (F/'controller.stderr').read_bytes()==b''
    expected=dec((F/'EXPECTED.json').read_bytes())
    logs=[]
    seen=set()
    for name,w in expected.items():
        prior=None
        for route in ('default','forced'):
            logs.append(f'{name} {route} exact\n')
            for phase in ('check','run'):
                stem=f'evidence/{name}.{route}.{phase}'
                row=group_rows[group,stem]
                j=row['normalized_json'].encode()
                d=dec(j)
                out=d['stdout'].encode()
                err=d['stderr'].encode()
                for alias in ('${FIXTURE}','${PIN}'):
                    assert row['json_replacements'][alias]==j.count(alias.encode())
                    assert row['stderr_replacements'][alias]==err.count(alias.encode())
                assert H(j)==row['normalized_json_sha256']
                assert H(err)==row['normalized_stderr_sha256']
                assert row['original_json_sha256']==hashes[stem+'.json']
                assert row['original_stderr_sha256']==d['stderr_sha256']==hashes[stem+'.stderr']
                assert H(out)==d['stdout_sha256']==hashes[stem+'.stdout']
                if not sum(row['stderr_replacements'].values()):
                    assert H(err)==row['original_stderr_sha256']
                else:
                    assert group=='sort' and phase=='run' and d['rc']==3
                    assert row['stderr_replacements']=={'${FIXTURE}':2,'${PIN}':1}
                assert d['env']==dict({'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'},**({'XSH_MODULE_PATH':'${FIXTURE}'} if group in ('error','intrinsic') else {}),**({'XSH_INTERNAL_TEST_FORCE_FRAMES':'1'} if route=='forced' else {}))
                assert d['command']==(['${PIN}/xsht','check','${FIXTURE}/'+name+'.xsh'] if phase=='check' else ['${PIN}/xsh','${FIXTURE}/'+name+'.xsh'])
                seen.update({stem+'.json',stem+'.stdout',stem+'.stderr'})
                if phase=='check':
                    assert d['rc']==0 and not out and re.fullmatch(rb'xsht check: [^\n]+\n',err)
                    checked+=1
                else:
                    assert d['rc']==w['rc'] and out==w['stdout'].encode()
                    if d['rc']==3:
                        line,cols=w['span'].split(':',1)
                        source=(F/(name+'.xsh')).read_text().splitlines()[int(line)-1]
                        assert '10 / n' in source
                        assert b'err: division-by-zero: division by zero\n' in err
                        assert ('at ${FIXTURE}/'+name+'.xsh:'+w['span']+'\n').encode() in err
                        assert source.encode() in err and b'^^^^^^' in err
                        assert b'executable: ${PIN}/xsh\n' in err
                    else:
                        assert not err
                    result=d['rc'],out,err
                    if prior is not None:assert prior==result
                    prior=result
                    executed+=1
    if group=='intrinsic':
        for n in ("controller.stdout","controller.stderr","controller.exit"):
            assert H((F/n).read_bytes())==hashes[n]
            seen.add(n)
    assert seen==hashes.keys()
    assert (F/'controller.stdout').read_text()==''.join(logs)
assert checked==executed==10
assert len(dec((P/'error/EXPECTED.json').read_bytes())['main']['stdout'].splitlines())==7
assert len(dec((P/'intrinsic/EXPECTED.json').read_bytes())['main']['stdout'].splitlines())==5
print('PASS: 17 frozen source/controller inputs and exact original 63-entry receipt hash bindings.')
print('PASS: 10 checker successes, 6 sort runs (4 exact first faults, 2 exact value observations), 2 ErrorTest seven-row runs, 2 intrinsic-message five-row runs, both route bytes exact.')
print('Ordinary pinned interpreter reference only; no native admission, build or dispatch result.')
