#!/usr/bin/env python3
"""Materialize exact stage and previous accepted observations, never execute a prior workload."""
from pathlib import Path as P
import gzip,tarfile,shutil,hashlib,subprocess as S,sys,os
repo,work,pins=map(lambda x:P(x).resolve(),sys.argv[1:4]);src=P(__file__).resolve().parent
base='8bb824e4b7f150e5bd83d306756d937b1ba54ee6';common='lab/singularity/convergence'; ex='experiments/singularity'; sha=lambda b:hashlib.sha256(b).hexdigest()
def show(p):return S.check_output(['git','-C',str(repo),'show',base+':'+p])
assert not work.exists();work.mkdir()
for n,h in [('xsh','67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'),('xsht','07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9')]:assert sha((pins/n).read_bytes())==h
for n in ('candidate','baseline','cases','evidence'):(work/n).mkdir()
for line in (src/'current-baseline-blobs.tsv').read_text().splitlines():
 name,blob=line.split('\t'); b=show(common+'/'+name);actual=S.check_output(['git','hash-object','--stdin'],input=b,text=False).decode().strip();assert actual==blob
 for n in ('baseline','candidate'):(work/n/name).write_bytes(b)
patch=(src/'candidate.patch').read_bytes();S.run(['patch','--dry-run','-p1'],cwd=work/'candidate',input=patch,check=True);S.run(['patch','-p1'],cwd=work/'candidate',input=patch,check=True)
for f,h in [('schemas.xsh','0ba36dd1848efa4ad5206624caff52804667e3978b9a19e91b6a8b4167a6c143'),('pipeline.xsh','8ca1c466ee53a346f57752e96545f6c32b330d835cb2201334bf7b2456f3325a')]:assert sha((work/'candidate'/f).read_bytes())==h
for f in ('stage1_compare.xsh','stage1_types.xsh','family_census.xsh'):shutil.copyfile(src/f,work/'candidate'/f)
for f in ('run_stage.py','run_reference.py','stage1-cases.json','scope-extension.json','schema135-090.superseding.json','owned-program-controls.json','legacy-nested-schema-control.json'):shutil.copyfile(src/f,work/f)
(work/'baseline'/'census.xsh').write_bytes(show('lab/lab199-tr-count-run/baseline/census.xsh'))
family=work/'family.json';family.write_bytes(show('lab/lab199-tr-count-run/frozen/family.json'))
# Reuse the existing immutable LAB194 materializer to reconstruct historical and family sources; do not run its workloads.
prior=work/'prior'; S.run([sys.executable,str(repo/ex/'lab194-wide-compiler/prepare.py'),str(repo),str(prior),str(pins)],check=True)
for f in ('full_compare','qualify_family','qualify_additional','fuel_controls','type_controls'):(work/'candidate'/f'{f}.xsh').write_bytes(show(f'{ex}/lab194-wide-compiler/{f}.xsh'))
(work/'candidate'/'lex_compare.xsh').write_bytes(show(f'{ex}/lab190-quote-prefix-iterator/lex_compare.xsh'))
(work/'candidate'/'prefix_compare.xsh').write_bytes(show(f'{ex}/lab198-prefix-iterator/prefix_compare.xsh'))
for f in ('lexical-controls','independent-lex'):(prior/'frozen'/f'{f}.json').write_bytes(show(f'{ex}/lab190-quote-prefix-iterator/{f}.json'))
(prior/'frozen'/'prefix-actual.json').write_bytes(gzip.decompress(show(f'{ex}/lab198-prefix-iterator/prefix-actual.json.gz')))
shutil.copyfile(prior/'evidence'/'historical-cases.tsv',prior/'historical-cases.tsv')
archive=show(f'{ex}/lab198-prefix-iterator/receipts-composition.tar.gz');assert sha(archive)=='d48fda8301483710f1ff27cb043fedb8f71c4a321f88d0bd836b4480e810cc03'
import io
with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as t:
 for m in t.getmembers():
  if m.isfile() and m.name.endswith('.stdout.gz') and P(m.name).name==m.name:(prior/'evidence'/m.name).write_bytes(t.extractfile(m).read())
print('Set STAGE1_PIN_DIR to',pins,'STAGE1_PRIOR_COMPOSITION to',prior,'STAGE1_FAMILY to',family)

# Final qualification composes only the independently accepted LAB201 lexer.
# Supplying its landed immutable ref also obtains exact direct probe inputs.
if len(sys.argv)>4:
 lab201_ref=sys.argv[4]; lab201='experiments/singularity/lab201-fixed-first-byte'
 def show201(path):return S.check_output(['git','-C',str(repo),'show',lab201_ref+':'+path])
 lexer=show201(common+'/lexer.xsh');assert sha(lexer)=='bd4ed552d91eed4b369fea0c1fc1927416461f9f58d143b3ca8620efa0a9b770'
 assert S.check_output(['git','hash-object','--stdin'],input=lexer).decode().strip()=='65667d2c2a6e430e8820e95de9d543d70805dd7a'
 shutil.copytree(work/'candidate',work/'combined');(work/'combined'/'lexer.xsh').write_bytes(lexer);(work/'combined-evidence').mkdir()
 probe=work/'lab201-probe';probe.mkdir();tail=show201(lab201+'/fixed-probe-tail.xsh');assert sha(tail)=='3d3e0aadcbf79f2449745135476350d9976f790101d057604e4bd4dd14407540'
 (probe/'lexer.xsh').write_bytes(lexer+tail);assert sha((probe/'lexer.xsh').read_bytes())=='265c7d207db57cb17551072f0f249292e0a6b631dd8ee761f11cc7f9dc3696f8'
 shutil.copyfile(work/'combined'/'numeric.xsh',probe/'numeric.xsh');(probe/'fixed_compare.xsh').write_bytes(show201(lab201+'/fixed_compare.xsh'));assert sha((probe/'fixed_compare.xsh').read_bytes())=='94b50ad754a56ab8952bbbd28f5ed95e86c0c4d5d09965951b6cf209b47dd57b'
 fixed=work/'fixed-actual.json';fixed.write_bytes(gzip.decompress(show201(lab201+'/fixed-actual.json.gz')));assert sha(fixed.read_bytes())=='a948823b119d3a591ab5bfbeb3758f551d773d7fd51ef74ee3115b86d46c797a'
 print('Set STAGE1_CANDIDATE to',work/'combined','STAGE1_EVIDENCE to',work/'combined-evidence','STAGE1_LEXER_SHA256=bd4ed552d91eed4b369fea0c1fc1927416461f9f58d143b3ca8620efa0a9b770','STAGE1_FIXED_FIXTURE to',fixed)
