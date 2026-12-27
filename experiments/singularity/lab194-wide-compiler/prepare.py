#!/usr/bin/env python3
"""Recreate exact LAB194 candidate, baseline, and fixtures in a fresh directory."""
import sys,subprocess as sp,pathlib as P,shutil,hashlib,csv
lab,work,bin=[P.Path(x).resolve() for x in sys.argv[1:4]];exp=P.Path(__file__).resolve().parent;base='fb65d094b9a00424f1a275cb70694b2240190518'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def show(p):return sp.check_output(['git','-C',str(lab),'show',f'{base}:{p}'])
assert not work.exists(); assert sha(bin/'xsh')=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d';assert sha(bin/'xsht')=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
work.mkdir();(work/'baseline').mkdir();(work/'historical').mkdir();(work/'frozen').mkdir();(work/'evidence').mkdir()
s='lab/singularity/convergence'; d='lab/lab194-wide-library'
for name in ('lexer','numeric','schemas','parser','function_parser','control_parser','pipeline','compare_modes'):
 (work/'baseline'/f'{name}.xsh').write_bytes(show(f'{s}/{name}.xsh'))
(work/'baseline/probe.xsh').write_bytes(show(f'{d}/probe.xsh'))
shutil.copyfile(exp/'baseline_full_compare.xsh',work/'baseline/full_compare.xsh')
for mode,patchname in [('candidate','intermediate.patch'),('bounded','candidate.patch')]:
 shutil.copytree(work/'baseline',work/mode);patch=(exp/patchname).read_text().replace('a/lab/singularity/convergence/','a/').replace('b/lab/singularity/convergence/','b/')
 for args in (['patch','--dry-run','-p1'],['patch','-p1']):sp.run(args,cwd=work/mode,input=patch.encode(),check=True)
for name in ('qualify_family','qualify_additional','fuel_controls','type_controls','full_compare'):shutil.copyfile(exp/f'{name}.xsh',work/'bounded'/f'{name}.xsh')
shutil.copytree(work/'bounded',work/'combined')
(work/'combined/lexer.xsh').write_bytes(sp.check_output(['git','-C',str(lab),'show','286e827887caceb6312b3ea5a2af7a3fd6b178f5:lab/singularity/convergence/lexer.xsh']))
assert sha(work/'combined/lexer.xsh')=='ffd0c0cdeddbd9e81f3592b7921c8632ad13edee5868e9268074f8eff7bfa413'
for name in ('preregistered-cases','feature-cases','full-family-cases','extension-controls'):(work/'frozen'/f'{name}.json').write_bytes(show(f'{d}/{name}.json'))
for name in ('additional-controls','additional-controls-final'):shutil.copyfile(exp/f'{name}.json',work/'frozen'/f'{name}.json')
# Use the existing immutable original fixture archive generator in a fresh folder.
a=work/'archive';a.mkdir();(a/'convergence').mkdir();(a/'convergence/freeze_batches.py').write_bytes(show(f'{s}/freeze_batches.py'))
for folder,names in {'lab103-collections-record':['prior47-adjusted.json','reference.json.gz.b64'],'lab83-mini-pipeline':['boundary-raw.jsonl.gz.b64'],'lab89-control-flow':['reference.json'],'lab95-bytes-library':['reference.json.gz.b64']}.items():
 (a/folder).mkdir()
 for name in names:(a/folder/name).write_bytes(show(f'lab/singularity/{folder}/{name}'))
sp.run([sys.executable,str(a/'convergence/freeze_batches.py'),str(work/'prior-generated')],check=True)
for path in (work/'prior-generated').glob('*.json'):shutil.copyfile(path,work/'historical'/path.name)
for name in ['result139-000','result139-035','result139-070','result139-105','schema135-000','schema135-030','schema135-060','schema135-090','schema135-120','schema-payload8']:(work/'historical'/f'{name}.json').write_bytes(show(f'{s}/{name}.json'))
shutil.copyfile(exp/'historical-cases.tsv',work/'evidence/historical-cases.tsv')
for row in csv.DictReader((work/'evidence/historical-cases.tsv').open(),delimiter='\t'):assert sha(work/'historical'/row['file'])==row['sha256']
shutil.copyfile(exp/'prior-census-holds.json',work/'evidence/prior-census-holds.json')
for name in ('run_historical','run_final_historical','run_family','run_family_remainder','run_combined_family','run_combined_historical','baseline_probe','check_additional_refs','independent_audit','audit_actual','audit_combined'):
 script=(exp/f'{name}.py').read_text().replace("root.parent/'xsh-release4201fdd5-shared/xsh'",repr(str(bin/'xsh'))).replace("r.parent/'xsh-release4201fdd5-shared/xsh'",repr(str(bin/'xsh'))).replace("r.parent/'xsh-release4201fdd5-shared'",'P.Path('+repr(str(bin))+')')
 (work/f'{name}.py').write_text(script)
print(work)
