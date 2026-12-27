#!/usr/bin/env python3
"""Materialize exact Stage2 composition and prior accepted receipts without workload execution."""
from pathlib import Path as P
import gzip,hashlib,io,tarfile,shutil,subprocess as S,sys
repo,work,pins=map(lambda x:P(x).resolve(),sys.argv[1:4]);src=P(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
base='360b0527be7e525e4c0c056a8f73ea79395ca4be';common='lab/singularity/convergence';exp='experiments/singularity/lab202-direct-literal-guards'
def show(p):return S.check_output(['git','-C',str(repo),'show',base+':'+p])
assert not work.exists();work.mkdir()
for n,h in [('xsh','67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'),('xsht','07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9')]:assert sha((pins/n).read_bytes())==h
prior=work/'lab202';prior.mkdir()
for name,digest in [('input-packet.tar.gz','2cdc2a56d06afca4260140191b0d9cbae223bc153de393b44a3c7157ee812551'),('receipts.tar.gz','b04524fc91f574084e55d89af81ac25727293afb7da1b265a37e4ad5add9f4a5')]:
 raw=show(exp+'/'+name);assert sha(raw)==digest
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as archive:
  for m in archive.getmembers():
   path=P(m.name);assert not path.is_absolute() and '..' not in path.parts
   if m.isdir():(prior/path).mkdir(parents=True,exist_ok=True);continue
   assert m.isfile();target=prior/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.extractfile(m).read())
# Check prior archive immutable manifests. Raw selected/semantic receipts remain independent oracles.
for manifest in ('INPUTS.sha256','RECEIPTS.sha256'):
 for line in (prior/manifest).read_text().splitlines():
  h,n=line.split(None,1);assert sha((prior/n).read_bytes())==h,n
for name in ('control_parser','function_parser','lexer','numeric','parser','pipeline','schemas'):
 b=show(common+'/'+name+'.xsh');assert b==(prior/'candidate'/f'{name}.xsh').read_bytes(),name
shutil.copytree(prior/'candidate',work/'combined');shutil.copytree(prior/'baseline',work/'baseline');(work/'combined-evidence').mkdir();(work/'evidence').mkdir()
patch=(src/'candidate.patch').read_bytes();S.run(['patch','--dry-run','-p1'],cwd=work/'combined',input=patch,check=True);S.run(['patch','-p1'],cwd=work/'combined',input=patch,check=True)
for line in (src/'combined-source-manifest.tsv').read_text().splitlines():
 name,blob,digest=line.split('\t');b=(work/'combined'/name).read_bytes();assert sha(b)==digest and S.check_output(['git','hash-object','--stdin'],input=b).decode().strip()==blob,name
for f in ('stage2_compare.xsh',):
 shutil.copyfile(src/f,work/'combined'/f);shutil.copyfile(src/f,work/'baseline'/f)
for f in ('run_stage2.py','run_stage2_tail.py','run_prior.py','source-cases.json','model-cases.json','combined-source-manifest.tsv'):
 shutil.copyfile(src/f,work/f)
owned=gzip.decompress((src/'owned-stage2-programs.json.gz').read_bytes());(work/'owned-stage2-programs.json').write_bytes(owned)
for line in (src/'OWNED-STAGE2.sha256').read_text().splitlines():
 h,n=line.split(None,1)
 if n=='owned-stage2-programs.json':assert sha(owned)==h
s1=work/'stage1';s1.mkdir();shutil.copytree(prior/'expected',s1/'combined-evidence')
for name in ('stage1-cases','scope-extension','owned-program-controls','legacy-nested-schema-control','schema135-090.superseding'):
 shutil.copyfile(prior/'frozen'/f'{name}.json',s1/f'{name}.json')
shutil.copytree(prior/'probe-candidate',work/'lab201-probe')
print('STAGE2_PIN_DIR',pins,'STAGE2_CANDIDATE',work/'combined','STAGE2_EVIDENCE',work/'combined-evidence')
print('STAGE2_STAGE1',s1,'STAGE2_OLD',prior,'STAGE2_FAMILY',prior/'frozen/tr-family.json','STAGE2_LAB202',prior,'STAGE2_PROBE',work/'lab201-probe')
