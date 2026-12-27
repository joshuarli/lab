#!/usr/bin/env python3
"""Replay exact Stage2, earlier and LAB202 accepted raw source receipts."""
from pathlib import Path as P
import os,gzip,csv
from run_stage3 import R,D,E,W,run,identity,sha
S2=P(os.environ.get('STAGE3_STAGE2',R.parent/'singularity-tr-stage2-private')); S1=P(os.environ.get('STAGE3_STAGE1',R.parent/'singularity-tr-stage1-private')); OLD=P(os.environ.get('STAGE3_OLD',R.parent/'singularity198-private/composition')); L202=P(os.environ.get('STAGE3_LAB202',R.parent/'singularity202-private')); PROBE=P(os.environ.get('STAGE3_PROBE',S2/'lab201-probe'))
def old(name,args,route='default'):
 out=run(name,args,route);want=gzip.decompress((S2/'combined-evidence'/(name+'.stdout.gz')).read_bytes());assert out==want,(name,sha(out),sha(want))
if __name__=='__main__':
 identity()
 for n in ('stage1_compare','stage1_types','stage2_compare','full_compare','qualify_family','qualify_additional','fuel_controls','type_controls','lex_compare','prefix_compare','fuel_compare'):
  run('check-'+n,['check','--format','json',n+'.xsh'],checker=True)
 for budget in (4096,16384):
  for route in ('default','forced'):
   old(f'stage2.{budget}.{route}',['stage2_compare.xsh','--',S2/'model-cases.json',budget],route)
   old(f'stage1.{budget}.{route}',['stage1_compare.xsh','--',S1/'stage1-cases.json',budget],route)
   old(f'scope-extension.{budget}.{route}',['stage1_compare.xsh','--',S1/'scope-extension.json',budget],route)
 for route in ('default','forced'):
  old('owned-stage2.'+route,['stage1_types.xsh','--',S2/'owned-stage2-programs.json'],route)
  old('owned-program-controls.'+route,['stage1_types.xsh','--',S1/'owned-program-controls.json'],route)
  old('legacy-nested-schema-control.'+route,['stage1_types.xsh','--',S1/'legacy-nested-schema-control.json'],route)
  for case,script in [('lexical-controls','lex_compare.xsh'),('independent-lex','lex_compare.xsh'),('prefix-actual','prefix_compare.xsh')]:
   old(f'{case}.{route}.composition',[script,'--',OLD/'frozen'/f'{case}.json'],route)
 for x in csv.DictReader((OLD/'historical-cases.tsv').open(),delimiter='\t'):
  n=x['file'];p=OLD/'historical'/n;assert sha(p.read_bytes())==x['sha256']
  if n=='schema135-090.json':p=S1/'schema135-090.superseding.json'
  for route in ('default','forced'):old(n+'.composed.historical.'+route,['full_compare.xsh','--',p],route)
 for script in ('fuel_controls.xsh','type_controls.xsh'):
  for route in ('default','forced'):old(f'{script}.{route}.composition',[script],route)
 for name in ('full-family-cases','extension-controls','preregistered-cases','feature-cases','additional-controls-final'):
  for budget in (4096,16384):
   for route in ('default','forced'):
    script='qualify_additional.xsh' if name=='additional-controls-final' else 'qualify_family.xsh'
    old(f'{name}.{budget}.{route}.composition',[script,'--',OLD/'frozen'/f'{name}.json',budget],route)
 run('check-lab201-fixed',['check','--format','json','fixed_compare.xsh'],checker=True,cwd=PROBE)
 for route in ('default','forced'):
  old(f'direct-lex.candidate.{route}',['lex_compare.xsh','--',L202/'frozen/direct-lex.json'],route)
  old(f'direct-prefix.candidate.{route}',['prefix_compare.xsh','--',L202/'frozen/direct-prefix.json'],route)
  out=run(f'fixed.probe-candidate.{route}',['fixed_compare.xsh','--',L202/'frozen/fixed-actual.json'],route,cwd=PROBE);assert out==gzip.decompress((S2/'combined-evidence'/f'fixed.probe-candidate.{route}.stdout.gz').read_bytes())
  for case in ('fleet-bytes-cases','projection-data32','schema143-source35','refusal-controls'):
   old(f'{case}.candidate.fuel.{route}',['fuel_compare.xsh','--',L202/'frozen'/f'{case}.json'],route)
 print('exact prior Stage2 + Stage1 + historical + LAB194 + LAB202 direct/selected',flush=True)
