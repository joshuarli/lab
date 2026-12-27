import argparse,json,pathlib,subprocess
p=argparse.ArgumentParser()
p.add_argument('product')
p.add_argument('cases')
a=p.parse_args()
cases=json.loads(pathlib.Path(a.cases).read_text())
d=pathlib.Path('receipts')/pathlib.Path(a.cases).stem; d.mkdir(parents=True,exist_ok=True)
for i,c in enumerate(cases):
 f=d/f'{i}.xsh';f.write_text(c['source'])
 for mode in ['default','forced']:
  env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
  if mode=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
  r=subprocess.run([a.product,str(f)],capture_output=True,text=True,timeout=15,env=env)
  actual=None
  try:actual=json.loads(r.stdout)
  except:pass
  print(json.dumps(dict(id=c['id'],mode=mode,rc=r.returncode,actual=actual,expected=c['expected'],ok=r.returncode==0 and actual==c['expected'],stdout=r.stdout,stderr=r.stderr)))
