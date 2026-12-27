#!/usr/bin/env python3
"""Exact Stage3 source materialization only, reusing qualified Stage2 archives."""
from pathlib import Path as P
import os,sys,subprocess as S,shutil,hashlib,tarfile,gzip,io
repo,work,pins=map(lambda x:P(x).resolve(),sys.argv[1:4]);src=P(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();base='18c8586fe348d34a1183bdef27f04ad27cf5a70a';exp='experiments/singularity/lab199-tr-record-lists';common='lab/singularity/convergence'
def show(p):return S.check_output(['git','-C',str(repo),'show',base+':'+p])
def unpack(raw,folder,mode='r:gz'):
 with tarfile.open(fileobj=io.BytesIO(raw),mode=mode) as t:
  for m in t.getmembers():
   n=P(m.name);assert not n.is_absolute() and '..' not in n.parts
   p=folder/n
   if m.isdir():p.mkdir(parents=True,exist_ok=True);continue
   assert m.isfile();p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(t.extractfile(m).read())
assert not work.exists();work.mkdir()
for n,h in [('xsh','67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'),('xsht','07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9')]:assert sha((pins/n).read_bytes())==h
artifact=P(os.environ.get('STAGE3_STAGE2_ARTIFACT',repo/exp))
if not artifact.is_dir():
 extracted=work/'prior-artifact';extracted.mkdir();unpack(S.check_output(['git','-C',str(repo),'archive','--format=tar',base,exp]),extracted,'r:');artifact=extracted/exp
for line in (artifact/'FILES.sha256').read_text().splitlines():
 h,n=line.split(None,1);assert sha((artifact/n).read_bytes())==h,n
s2=work/'stage2';S.run([sys.executable,str(artifact/'prepare.py'),str(repo),str(s2),str(pins)],check=True)
raw=(artifact/'receipts-combined.tar.gz').read_bytes();assert sha(raw)=='8d643303ccbf7da6e5356e605f5e6086f3fc7af71a44e8c43e433dcdf9bd3229';unpack(raw,s2)
for name in ('control_parser','function_parser','lexer','numeric','parser','pipeline','schemas'):
 b=show(common+'/'+name+'.xsh');assert b==(s2/'combined'/f'{name}.xsh').read_bytes(),name
shutil.copytree(s2/'combined',work/'candidate');shutil.copytree(s2/'combined',work/'baseline');(work/'evidence').mkdir()
patch=(src/'candidate.patch').read_bytes();S.run(['patch','--dry-run','-p1'],cwd=work/'candidate',input=patch,check=True);S.run(['patch','-p1'],cwd=work/'candidate',input=patch,check=True)
for line in (src/'candidate-source-manifest.tsv').read_text().splitlines():
 name,blob,digest=line.split('\t');b=(work/'candidate'/name).read_bytes();assert sha(b)==digest and S.check_output(['git','hash-object','--stdin'],input=b).decode().strip()==blob,name
for n in ('stage3_compare.xsh',):
 shutil.copyfile(src/n,work/'candidate'/n);shutil.copyfile(src/n,work/'baseline'/n)
for n in ('run_stage3.py','run_prior.py','run_tail.py','run_additional.py','controlled-model.json','candidate-source-manifest.tsv'):
 shutil.copyfile(src/n,work/n)
(work/'owned-stage3-programs.json').write_bytes(gzip.decompress((src/'owned-stage3-programs.json.gz').read_bytes()))
for line in (src/'OWNED.sha256').read_text().splitlines():
 h,n=line.split(None,1)
 if n=='owned-stage3-programs.json':assert sha((work/n).read_bytes())==h
# Independent source witness archive includes frozen original product oracle and exact controls.
witness=work/'witness';witness.mkdir();unpack((src/'product-reference-packet.tar.gz').read_bytes(),witness)
for n,h in [('family.json','aaa7e13288a2ee687a87d5de058d13fe62bfbd5c7918422b9602f513aeb940d2'),('stage3-controlled.json','eafd02a7d49dfbf2ae7c57b6685416ae624e0266becd091c94eb6a560e62778e'),('stage3-model-dispositions.json','5f82861183bdb24448aaa8843d6c1b5d9b94c56304c3fc1ef37663a1024e0c8a')]:assert sha((witness/'frozen'/n).read_bytes())==h
additional=work/'additional';additional.mkdir();unpack((src/'additional-reference-packet.tar.gz').read_bytes(),additional)
add=additional/'frozen'/'additional.json';assert sha(add.read_bytes())=='1a866a5d268c50895dd4d797bbaaec08d410610db58844afac0b6b9bc2d1a5e1' and add.read_bytes()==(src/'additional.json').read_bytes()
print('STAGE3_ADDITIONAL',add)
print('STAGE3_PIN_DIR',pins,'STAGE3_WITNESS',witness/'frozen','STAGE3_STAGE2',s2,'STAGE3_STAGE1',s2/'stage1','STAGE3_OLD',s2/'lab202','STAGE3_LAB202',s2/'lab202','STAGE3_PROBE',s2/'lab201-probe')
