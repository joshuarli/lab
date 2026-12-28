"""Read-only audit of already recorded LAB203 follow-up; no archive extraction or XSH run."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import re
import sys
import tarfile

P = Path(__file__).resolve().parent
O = Path(sys.argv[1]) if len(sys.argv) == 2 else P.parent/'lab203-record-composition'
H = lambda b: hashlib.sha256(b).hexdigest()
ORIGINAL = {
    'input-packet.tar.gz': ('1d847677a35ec48f9512f9a6837a2ebfb24f48946fd91173a95d08245debf751', 88),
    'receipts-public.tar.gz': ('856c0671ca185e3a580277ee8044da5533c48ce3b9c02716ef8c999296d13c67', 213),
}
BINARIES = {
    'product/xsh': 'd1f1127e573f18a03a74adcb113183d681f888260be65e16df3b9751e38e9b65',
    'product/xsht': '35bcf804651ef11dc349eb30c8fa6714114c7055e80d8184e0312b8e3ed43231',
}
def read_archive(path, digest, count):
    assert H(path.read_bytes()) == digest
    data = {}
    with tarfile.open(path,'r:gz') as t:
        for m in t:
            n = PurePosixPath(m.name)
            assert m.isfile() and not n.is_absolute() and '..' not in n.parts
            assert m.name == str(n) and m.name not in data and m.size < 8*1024**2
            data[m.name] = t.extractfile(m).read()
    assert len(data) == count
    return data

def manifest(b):
    result = {}
    for line in b.decode().splitlines():
        h,n = line.split('  ',1)
        assert n not in result
        result[n] = h
    return result

def unique(pairs):
    d = {}
    for k,v in pairs:
        assert k not in d
        d[k] = v
    return d

def decode(b):
    return json.loads(b, object_pairs_hook=unique,parse_constant=lambda k: (_ for _ in ()).throw(ValueError(k)))

def equal(a,b):
    if type(a) is not type(b): return False
    if type(a) is dict:return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if type(a) is list:return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return a==b

original = {}
for name,(digest,count) in ORIGINAL.items():
    for n,b in read_archive(O/name,digest,count).items():
        assert n not in original or original[n] == b
        original[n]=b
normal = {d['path']:d for d in decode(original['NORMALIZATION.json'])['affected_files']}
assert H((P/'INPUTS.sha256').read_bytes()) == '9186d1e8cebc54cbc3646877bb0b96ecf8350bbdd7fe07d2f7ce264fb57a54d3'
ins=manifest((P/'INPUTS.sha256').read_bytes())
assert len(ins)==49
binary_holds=0; normalized=0
for name,digest in ins.items():
    if name.startswith('../singularity203-private/'):
        n=name.removeprefix('../singularity203-private/')
        if n in BINARIES:
            assert digest==BINARIES[n]
            binary_holds+=1
            continue
        b=original[n]
        if n in normal:
            d=normal[n]
            assert digest==d['original_sha256'] and H(b)==d['normalized_sha256']
            normalized+=1
            continue
    else:
        b=(P/name).read_bytes()
    assert H(b)==digest,name
assert binary_holds==2 and normalized==2
assert H((P/'EVIDENCE.sha256').read_bytes()) == '1fc043bce3188e10aaf444c026431f9548f38447a095b1b2c327cbf772f369b9'
raw=read_archive(P/'receipts.tar.gz','72672ec30a771b432e855e090a3e4347820914d3b7541b5a0e9faf184cde8137',27)
ev=manifest((P/'EVIDENCE.sha256').read_bytes())
assert ev.keys()==raw.keys()
assert all(H(raw[n])==h for n,h in ev.items())
for n,h in manifest((P/'independent-review/FILES.sha256').read_bytes()).items():
    assert H((P/'independent-review'/n).read_bytes())==h
for n in ('incumbent-stage','incumbent-one-sided-stage'):
    old=original['frozen/'+n+'.xsh']
    before=b'  print json.encode({staged:, combined: attach(staged, case.qualification)})?'
    after=b'  let combined = attach(staged, case.qualification)\n  print json.encode({staged: staged, combined: combined})?'
    assert old.count(before)==1 and (P/'frozen'/f'{n}.xsh').read_bytes()==old.replace(before,after)
old='amendment2/evidence/'
assert original[old+'resume.exit']==b'1\n'
assert original[old+'incumbent-stage.xsh.check.exit']==b'2\n'
assert b'parse.expected-expression' in original[old+'incumbent-stage.xsh.check.stdout']
cases=(P/'frozen/cases.json').read_bytes()
assert cases==original['amendment2/actual-work/incumbent-cases.json']
expected=decode((P/'frozen/expected.json').read_bytes())
oracle=[]
for i,c in enumerate(decode(cases)):
    st=f'amendment2/actual-work/stage-{i}-'
    a=original[st+'default/assets/buildlib-xsh.zip']
    l=original[st+'default/xsh-library.lock']
    assert a==original[st+'forced/assets/buildlib-xsh.zip'] and l==original[st+'forced/xsh-library.lock']
    rev=original[old+f'git-revision-{i}.stdout'].decode().strip()
    tag='release-'+rev
    source=dict(source_revision=rev,release_tag=tag,archive_url='https://github.com/laputa-systems/buildlib/releases/download/'+tag+'/buildlib-xsh.zip',state='staged-only')
    artifact=dict(archive_bytes=len(a),archive_sha256=H(a),library_lock_sha256=H(l))
    q=dict(qualified_revision=rev,qualified_archive_sha256=H(a),qualified_lock_sha256=H(l),qualified=True)
    assert equal(c,dict(source=source,artifact=artifact,qualification=q))
    oracle.append(dict(staged=source|artifact,combined=source|artifact|q))
assert len(oracle)==2 and equal(oracle,expected)
all_raw=[]
assert raw['evidence/controller.exit']==b'0\n'
for n in ('xsh','xsht'):
    name='evidence/'+n+'.version'
    assert raw[name+'.exit']==b'0\n'
    assert b'1e120b4f4ded33c6279bcdfa881cb00241e5298c' in raw[name+'.stdout']+raw[name+'.stderr']
for n in ('incumbent-stage','incumbent-one-sided-stage'):
    name='evidence/'+n+'.check'
    assert raw[name+'.exit']==b'0\n' and raw[name+'.stdout']==b''
    assert re.fullmatch(rb'xsht check: [^\n]+\n',raw[name+'.stderr'])
    for route in ('default','forced'):
        name='evidence/'+n+'.'+route
        b=raw[name+'.stdout']
        assert raw[name+'.exit']==b'0\n' and raw[name+'.stderr']==b''
        assert equal([decode(row) for row in b.splitlines()],oracle)
        all_raw.append(b)
assert len(all_raw)==4 and all(b==all_raw[0] for b in all_raw)
assert len(all_raw[0])==2520 and H(all_raw[0])=='dfeb99d531ab1d510a13b21075c0a2caa1b99575d2407a29b64531e5f294cf8d'
print('PASS 47 frozen available inputs, 2 pinned binary hash-only identities, 27 exact raw files, original hold unchanged.')
print('PASS 2 checker and 4 comparator runtime rc0, 8 exact typed result rows, all 4 output bytes identical.')
