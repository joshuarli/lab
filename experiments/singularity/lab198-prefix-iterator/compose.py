#!/usr/bin/env python3
"""Exact composition replay using prior LAB194 accepted archives; no new economics."""
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import resource
import re
import subprocess as sp
import tarfile

R=Path(__file__).resolve().parent
BIN=R.parent.parent/'xsh-release4201fdd5-shared'
sha=lambda b:hashlib.sha256(b).hexdigest()

def guard():
    available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
    assert available>=1536*1024,('insufficient memory',available)

def limit():
    resource.setrlimit(resource.RLIMIT_AS,(1536*1024**2,1536*1024**2))

def read_archive(archive,path):
    with tarfile.open(archive,'r:gz') as t:
        return t.extractfile(path).read()

def exec_one(name,args,route='default',checker=False):
    guard()
    env=dict(os.environ,XSH_PREPARED_CACHE='off')
    env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
    if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    p=sp.run(['nice','-n','10',str(BIN/('xsht' if checker else 'xsh')),*map(str,args)],
        cwd=R/'candidate',env=env,capture_output=True,timeout=180,preexec_fn=limit)
    (R/'evidence'/f'{name}.stdout.gz').write_bytes(gzip.compress(p.stdout,mtime=0))
    (R/'evidence'/f'{name}.stderr').write_bytes(p.stderr)
    assert p.returncode==0,(name,p.returncode,p.stderr)
    if checker:
        assert not p.stdout and re.fullmatch(rb'xsht check: [^\n]+\n',p.stderr),(name,p.stdout,p.stderr)
    else: assert not p.stderr,(name,p.stderr)
    print(name,p.returncode,len(p.stdout),sha(p.stdout),flush=True)
    return p.stdout

def one_check():
    for rel in ('pipeline','parser','schemas','lexer','control_parser','function_parser','numeric','full_compare','qualify_family','qualify_additional','fuel_controls','type_controls','lex_compare','prefix_compare'):
        exec_one(f'check-{rel}',['check','--format','json',rel+'.xsh'],checker=True)

def verify_inputs():
    assert sha((BIN/'xsh').read_bytes())=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
    assert sha((BIN/'xsht').read_bytes())=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
    for file,digest in [
      ('archive/receipts-historical.tar.gz','8ad4dfe290a2752c52e92b38ceec87802299ebe3236720ec6ec58563f5b0907b'),
      ('archive/receipts-family.tar.gz','92a4b387f913ce4300f532396c248289af72636c264ca7ac1f0a224285af2f8e'),
      ('archive/receipts-misc.tar.gz','7ef792054f956e332d12d7b3bfd56e4d4ad5f8029c55c85409388eeb725aafae'),
      ('candidate/pipeline.xsh','236854affc75999f7e5363e75c2ef7e4fa9f356e4661756ae5a5d7d8e90d498a'),
      ('candidate/parser.xsh','edfc31815320218caf02d1b56154b6485006197dee45823de336ceda96fb0ad9'),
      ('candidate/schemas.xsh','c62cb14bcc820eb9c0ab99b4b6e4d7c89a116d78f6506853ca4f02b11034f13a'),
      ('candidate/lexer.xsh','ffd0c0cdeddbd9e81f3592b7921c8632ad13edee5868e9268074f8eff7bfa413'),
      ('candidate/control_parser.xsh','14e75b5cf2abda8a798014310cb7314ba6e40abdd74ff216693ff0fb202268d2'),
      ('candidate/function_parser.xsh','06e15edf20003028ad0b99391cd07cfc258ea4d276e2e01c6fdb9a791305e02f'),
      ('candidate/numeric.xsh','03727217178faf0526527efb6ae017fa27571dc55241a96a1f8ef1058a65c26c'),
      ('frozen/full-family-cases.json','a5a61ed45f5753affc2710f34406950120288ee304a50a501e0d201ca63edaf4'),
      ('frozen/extension-controls.json','a819ca31f96f728e6e824c85e953249432a9a38429ff476d50155667104f7e2a'),
      ('frozen/preregistered-cases.json','596554313f66b859044c7712bdcdeadf1cbacd7816f4d2e7aae06c1d1788ff4f'),
      ('frozen/feature-cases.json','bd1722bb0a3fc8fe09c11ca4198fd59750088c0d82cd606dfb8e0d05f39ea14c'),
      ('frozen/additional-controls-final.json','abb675825f6f911eba63d2dffe2cee16b8ef1078ca170aaeb1604fc648f4cb56'),
      ('frozen/prefix-actual.json','048d57063fd21f3234f97733887ad2306dc656379c999d530ca0597646faae05'),
      ('frozen/lexical-controls.json','07454ab5e0f4b4bba0aa70e7f62ac0930c8d77fa35106071e37bac96c4ff2850'),
      ('frozen/independent-lex.json','36a3eb359795bcc396be50e3b2de68f68f5c1df1f97ae90040b93d023b3be6b3'),
      ('historical-cases.tsv','d5649e43ccb12bbb586c224513ea2f310f242d9203dba5fab4b8a49449aaf7a9'),
    ]: assert sha((R/file).read_bytes())==digest,(file,sha((R/file).read_bytes()))
    assert sha((R.parent/'receipts-isolated.tar.gz').read_bytes())=='f913890c6658407dbb3dfd64e2d7144c542448d9ca31490166f7f27d150a893a'

def lexical():
    archive=R.parent/'receipts-isolated.tar.gz'
    for route in ('default','forced'):
        for case,script in [('lexical-controls','lex_compare.xsh'),('independent-lex','lex_compare.xsh'),('prefix-actual','prefix_compare.xsh')]:
            out=exec_one(f'{case}.{route}.composition',[script,'--',R/'frozen'/f'{case}.json'],route)
            expected=gzip.decompress(read_archive(archive,f'{case}.candidate.{route}.stdout.gz'))
            assert out==expected,(case,route)

def historical():
    with (R/'evidence/composed-historical.jsonl').open('w') as f:
        for x in csv.DictReader((R/'historical-cases.tsv').open(),delimiter='\t'):
            n=x['file'];p=R/'historical'/n
            assert sha(p.read_bytes())==x['sha256']
            out=exec_one(n+'.composed.historical',['full_compare.xsh','--',p])
            expected=gzip.decompress(read_archive(R/'archive/receipts-historical.tar.gz',n+'.combined.stdout.gz'))
            row=dict(file=n,count=int(x['count']),exact=out==expected,sha256=sha(out),summary=out.splitlines()[-1].decode())
            f.write(json.dumps(row,sort_keys=True)+'\n');f.flush();assert row['exact'],row

def family():
    with (R/'evidence/composed-family.jsonl').open('w') as f:
        for script in ('fuel_controls.xsh','type_controls.xsh'):
            for route in ('default','forced'):
                out=exec_one(f'{script}.{route}.composition',[script],route)
                expected=read_archive(R/'archive/receipts-misc.tar.gz',f'{script}.{route}.combined.stdout')
                assert out==expected,(script,route)
        for name in ('full-family-cases','extension-controls','preregistered-cases','feature-cases','additional-controls-final'):
            for budget in (4096,16384):
                for route in ('default','forced'):
                    script='qualify_additional.xsh' if name=='additional-controls-final' else 'qualify_family.xsh'
                    out=exec_one(f'{name}.{budget}.{route}.composition',[script,'--',R/'frozen'/f'{name}.json',budget],route)
                    old=read_archive(R/'archive/receipts-family.tar.gz',f'{name}.{budget}.{route}.combined.stdout.gz')
                    expected=gzip.decompress(old)
                    row=dict(file=name,budget=budget,route=route,rows=len(out.splitlines()),exact=out==expected,sha256=sha(out))
                    f.write(json.dumps(row,sort_keys=True)+'\n');f.flush();assert row['exact'],row

if __name__=='__main__':
    verify_inputs()
    one_check(); lexical(); historical(); family()
