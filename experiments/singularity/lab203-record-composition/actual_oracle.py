#!/usr/bin/env python3
"""Independent actual Buildlib fixture oracle. Check local staged bytes,
committed module identity and deterministic receipt, not a field-only proof.
No source mutations or actual deployment/qualification service.
"""
from pathlib import Path
import hashlib,json,zipfile,io

def digest(data):return hashlib.sha256(data).hexdigest()
def git_commit_identity(raw):return hashlib.sha1(b'commit '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

def verify_stage(stage,revision,fixture,committed):
    stage=Path(stage);archive=(stage/'assets/buildlib-xsh.zip').read_bytes();lock=(stage/'xsh-library.lock').read_bytes()
    expected_tag=f'release-{revision}';url=f'https://github.com/laputa-systems/buildlib/releases/download/{expected_tag}/buildlib-xsh.zip'
    expected={ 'state':'staged-only','source_revision':revision,'release_tag':expected_tag,'archive_url':url,'archive_bytes':len(archive),'archive_sha256':digest(archive),'library_lock_sha256':digest(lock)}
    expected_receipt=''.join(f'{k} {v}\n' for k,v in expected.items()).encode()
    assert (stage/'promotion-receipt.txt').read_bytes()==expected_receipt
    assert (stage/'assets/SHA256SUMS').read_bytes()==f'{digest(archive)}  buildlib-xsh.zip\n'.encode()
    with zipfile.ZipFile(io.BytesIO(archive),'r') as z:
        assert z.namelist()==[fixture['module_name']] and z.testzip() is None
        assert z.read(fixture['module_name'])==committed
    lines=fixture['runtime_rows']+[f'archive {url} {len(archive)} {digest(archive)}',f'module {fixture["module_name"]} {digest(committed)}']
    assert lock==('\n'.join(lines)+'\n').encode()
    paths=sorted(str(p.relative_to(stage)) for p in stage.rglob('*') if p.is_file())
    assert paths==['assets/SHA256SUMS','assets/buildlib-xsh.zip','promotion-receipt.txt','xsh-library.lock']
    # Only the actual receipt hash/bytes/revision observation as independent
    # external argument. Do not infer an authority from serialized row type.
    witness={k:expected[k] for k in ('source_revision','archive_bytes','archive_sha256','library_lock_sha256')}
    return expected,witness,archive,lock

def canonical_manifest(c):
    base={'schema_version':1,'product':c['product'],'version':c['version'],'target':c['target'],'source_revision':c['revision'],'sources_lock_sha256':c['lock_sha']}
    extra=json.loads(c['extra'])
    if set(base)&set(extra):return None
    def canonical(x):
        if isinstance(x,dict):return {k:canonical(v) for k,v in sorted(x.items())}
        if isinstance(x,list):return [canonical(v) for v in x]
        return x
    return json.dumps(dict(base,**canonical(extra)),ensure_ascii=True,indent=2)+'\n'
