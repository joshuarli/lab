"""Offline reconstruction and complete-prefix observation only. No source execution."""
from pathlib import Path,PurePosixPath
import base64,hashlib,io,json,tarfile
P=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        assert k not in out,k
        out[k]=v
    return out
def dec(x):
    return json.loads(x,object_pairs_hook=unique,parse_constant=lambda k:(_ for _ in ()).throw(ValueError(k)))
def eq(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(eq(a[k],b[k])for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(eq(x,y)for x,y in zip(a,b))
    return a==b
def manifest(b):
    out={}
    for l in b.decode().splitlines():
        h,n=l.split('  ',1);assert n not in out;out[n]=h
    return out
def archive(meta):
    paths=sorted(P.glob(meta['archive']+'.base64.part-*'));assert len(paths)==meta['parts']
    data=base64.b64decode(b''.join(x.read_bytes().strip()for x in paths),validate=True)
    assert len(data)==meta['bytes'] and H(data)==meta['sha256']
    out={}
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as t:
        for m in t.getmembers():
            n=PurePosixPath(m.name)
            assert m.isfile() and not n.is_absolute() and '..' not in n.parts and n.as_posix()==m.name and m.name not in out
            assert 0<=m.size<=2*1024**2
            out[m.name]=t.extractfile(m).read()
    return out
meta=dec((P/'ARCHIVES.json').read_bytes())
assert len(meta)==2
F,R=map(archive,meta)
assert len(F)==25 and len(R)==27
assert {n:H(b)for n,b in F.items()}==manifest((P/'FROZEN-ARCHIVE.sha256').read_bytes())
assert {n:H(b)for n,b in R.items()}==manifest((P/'NORMALIZED-RAW.sha256').read_bytes())
old=manifest((P/'ORIGINAL-RAW.sha256').read_bytes())
norm=dec((P/'PATH-NORMALIZATION.json').read_bytes())
alias=norm['alias'].encode();assert len(alias)==norm['prefix_length']==31
changes={x['file']:x for x in norm['records']}
assert set(changes)=={'amendment/evidence/checker.stdout','derivative/evidence/default.stdout'}
for n,b in R.items():
    if n in changes:
        x=changes[n];assert old[n]==x['original_sha256'] and H(b)==x['normalized_sha256']
        assert len(b)==x['bytes'] and b.count(alias)==x['path_substitutions']==4
    else:assert H(b)==old[n]
# Original manifests: external pinned binaries and full test-file identity
# are recorded anchors, not distributed or invoked by this portable verifier.
for n,h in manifest(F['INPUTS.sha256']).items():
    if n in F:assert H(F[n])==h,n
    elif n=='../xsh-current/core/lib/system_report.xsh':assert H(F['donor/system_report.xsh'])==h
    else:assert n in ('../xsh-current/tests/xsh/system-report.xsh','../xsh-release4201fdd5-shared/xsh','../xsh-release4201fdd5-shared/xsht')
for n,h in manifest(F['HARNESS.sha256']).items():assert H(F[n])==h
# Relative '../' paths within original recorded manifests are resolved
# as dictionary names only, never filesystem traversal.
for d,stem in [('amendment','AMENDMENT.sha256'),('derivative','DERIVATIVE.sha256')]:
    for n,h in manifest(F[d+'/'+stem]).items():
        k=n[3:] if n.startswith('../') else d+'/'+n
        assert H(F[k])==h,k
    for n,h in manifest(F[d+'/EVIDENCE.sha256']).items():assert old[d+'/'+n]==h
for d in ('frozen','amendment','derivative'):
    prefix=b'use core.lib.system_report as report_model\n\n'+F['frozen/fixture-source.xsh']+b'\n'
    assert F[d+'/runner.xsh']==prefix+F[d+'/observer.xsh']
assert R['amendment/evidence/checker.exit']==b'2\n' and R['amendment/evidence/controller.exit']==b'1\n'
assert not any(n.startswith('amendment/evidence/default')or n.startswith('amendment/evidence/forced')for n in R)
old_diags=[dec(l)for l in R['amendment/evidence/checker.stdout'].splitlines()]
assert [(x['code'],x['start_line'])for x in old_diags]==[('check.error-removed',622),('check.error-removed',671)]
assert all('error `.kind` was removed' in x['message']for x in old_diags)
assert R['derivative/evidence/checker.exit']==b'0\n' and R['derivative/evidence/checker.stdout']==b''
assert R['derivative/evidence/default.exit']==b'-25\n' and R['derivative/evidence/default.stderr']==b''
assert R['derivative/evidence/controller.exit']==b'1\n'
assert dec(R['derivative/evidence/disposition.json'])==dict(route='default',rc=-25,executed=True,disposition='runtime-held')
assert not any(n.startswith('derivative/evidence/forced')for n in R)
b=R['derivative/evidence/default.stdout'];assert len(b)==1048576
parts=b.split(b'\n');assert len(parts)==26 and len(parts[-1])==45989
rows=[dec(x)for x in parts[:-1]]  # Never parse the incomplete tail.
exp=dec(F['frozen/expected.json'])
cases=dec(F['frozen/cases.json'])
def text(a,b):return a is not None and b is not None and a['ok'] is True and b['ok'] is True and eq(dec(a['text']),dec(b['text']))
def byte(a,b):return a is not None and b is not None and a['ok'] is True and b['ok'] is True and a['text']==b['text']
def report(a,b):
    if a['ok']is not b['ok']:return [False,False]
    if not a['ok']:
        same=a['kind'] is not None and a['kind']==b['kind'] and a['message']==b['message'] and a['invalid_data_facet']==b['invalid_data_facet']
        return [same,same]
    return [text(a['raw'],b['raw']) and text(a['probe'],b['probe']),byte(a['raw'],b['raw']) and byte(a['probe'],b['probe'])]
def differences(a,b,path=()):
    if type(a)is not type(b):yield path;return
    if isinstance(a,dict):
        for k in sorted(a.keys()|b.keys()):
            if k not in a or k not in b:yield path+(k,)
            else:yield from differences(a[k],b[k],path+(k,))
    elif isinstance(a,list):
        if len(a)!=len(b):yield path
        for i,(x,y)in enumerate(zip(a,b)):yield from differences(x,y,path+(i,))
    elif a!=b:yield path
def probe(id,sensitive):
    want=exp['baseline_typed_probe_common']|exp['probe_overrides'].get(id,{})
    if not sensitive:
        want={**want,'roots':['redacted']*len(want['roots']),'namespace_states':['redacted' if s=='observed' else s for s in want['namespace_states']],'visible_cgroup':None,'group_path_state':'redacted','network_address_state':'redacted','network_attribute_state':'redacted','redacted':True}
    return want
raw=[];pairs=[];i=0
for case in cases:
    if i==len(rows):break
    id=case['id'];r=rows[i];i+=1
    assert r['id']==id and r['phase']=='raw-decode'
    a,b=r['baseline'],r['direct']
    assert a['ok']is exp['baseline_status'][id]
    if id in exp['baseline_exact_diagnostics']:assert [a['kind'],a['message']]==exp['baseline_exact_diagnostics'][id]
    out=dict(id=id,baseline_ok=a['ok'],direct_ok=b['ok'],raw_semantic_byte=report(a,b))
    if a['ok']:
        assert a['probe']['ok'] and eq(dec(a['probe']['text']),probe(id,True))
    if a['ok']and b['ok']:
        out['probe_semantic_byte']=[text(a['probe'],b['probe']),byte(a['probe'],b['probe'])]
        out['raw_difference_paths']=[list(x)for x in differences(dec(a['raw']['text']),dec(b['raw']['text']))]
    elif not a['ok']:
        out['baseline_kind']=a['kind'];out['direct_kind']=b['kind']
        out['same_message']=a['message']==b['message']
    raw.append(out)
    if not a['ok']:continue
    for sensitive in (True,False):
        for pretty in (False,True):
            if i==len(rows):break
            r,c=rows[i:i+2];i+=2
            for x,phase in ((r,'encode'),(c,'canonical-decode')):
                assert x['id']==id and x['phase']==phase and x['sensitive']is sensitive and x['pretty']is pretty
            a,b=r['baseline'],r['direct'];assert a['ok']and dec(a['text'])['redacted'] is not sensitive
            assert 'mount-secret' not in a['text']
            if not sensitive:assert 'private-build-host' not in a['text']
            assert c['baseline']['ok'] and c['baseline']['probe']['ok'] and eq(dec(c['baseline']['probe']['text']),probe(id,sensitive))
            o,n=c['baseline_reencode'],c['direct_reencode']
            pair=dict(id=id,sensitive=sensitive,pretty=pretty,encode=[text(a,b),byte(a,b)],canonical=report(c['baseline'],c['direct']),baseline_reencode=[text(o,a),byte(o,a)],direct_reencode=[text(o,n),byte(o,n)])
            assert all(all(pair[k])for k in ('encode','canonical','baseline_reencode','direct_reencode'));pairs.append(pair)
assert i==len(rows) and len(raw)==7 and len(pairs)==9
assert [x['id']for x in raw]==[c['id']for c in cases[:7]]
assert all(x['raw_semantic_byte']==[False,False]for x in raw)
assert all(x['probe_semantic_byte']==[True,True] and len(x['raw_difference_paths'])==4 for x in raw[:2])
assert all(x['baseline_kind']=='SystemReportError.InvalidJson' and x['direct_kind']is None and not x['same_message']for x in raw[2:6])
assert raw[6]['baseline_ok'] and not raw[6]['direct_ok']
summary=dict(complete_rows=len(rows),incomplete_tail_bytes=len(parts[-1]),raw_observations=raw,canonical_pairs=pairs,disposition='runtime-held; no exhaustive or cross-route parity')
assert eq(summary,dec((P/'PREFIX-OBSERVATIONS.json').read_bytes()))
print('exact frozen/held manifests, safe archives and 25 complete prefix rows verified; 9 canonical mode pairs exact; held')
