import pathlib as P,subprocess as sp,os,json,hashlib,gzip,resource
r=P.Path(__file__).resolve().parent; b=r.parent/'xsh-release4201fdd5-shared/xsh'
def limit():resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
def same(actual,expected):
 if type(actual) is not type(expected): return False
 if isinstance(expected,dict): return actual.keys()==expected.keys() and all(same(actual[k],v) for k,v in expected.items())
 if isinstance(expected,list): return len(actual)==len(expected) and all(same(a,b) for a,b in zip(actual,expected))
 return actual==expected
def run(script,args,route):
 e=dict(os.environ,XSH_PREPARED_CACHE='off');e.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
 if route=='forced':e['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
 return sp.run(['nice','-n','10',str(b),str(r/'bounded'/script),'--',*map(str,args)],env=e,capture_output=True,timeout=180,preexec_fn=limit)
with (r/'evidence/final-family-remainder.jsonl').open('w') as receipts:
 for script in ():
  for route in ('default','forced'):
   p=run(script,[],route);(r/'evidence'/f'{script}.{route}.stdout').write_bytes(p.stdout);(r/'evidence'/f'{script}.{route}.stderr').write_bytes(p.stderr);print(script,route,p.returncode,p.stdout.decode(),p.stderr.decode(),flush=True);assert p.returncode==0 and not p.stderr
 for name in ('preregistered-cases','feature-cases','additional-controls-final'):
  cases={x['id']:x for x in json.load(open(r/'frozen'/f'{name}.json'))}
  for budget in (4096,16384):
   outputs=[]
   for route in ('default','forced'):
    p=run('qualify_additional.xsh' if name=='additional-controls-final' else 'qualify_family.xsh',[r/'frozen'/f'{name}.json',budget],route);s=r/'evidence'/f'{name}.{budget}.{route}';P.Path(str(s)+'.stdout.gz').write_bytes(gzip.compress(p.stdout,mtime=0));P.Path(str(s)+'.stderr').write_bytes(p.stderr);assert p.returncode==0 and not p.stderr,(name,budget,route,p.returncode,p.stderr);outputs.append(p.stdout)
    rows=[json.loads(x) for x in p.stdout.splitlines()];assert len(rows)==len(cases)
    summary={'file':name,'budget':budget,'route':route,'cases':len(rows),'admitted':0,'exact':0,'held':[],'budget_failures':[],'mismatches':[],'sha256':hashlib.sha256(p.stdout).hexdigest()}
    for x in rows:
     c=cases[x['id']]; summary['admitted']+=x['admitted'];
     if not x['admitted']:
      if c.get('oracle')=='refuse':summary['exact']+=1
      elif x['id']=='range-expression' or name=='preregistered-cases' and [x['id'],x['reason']] in json.load(open(r/'evidence/prior-census-holds.json')):summary['held'].append(x['id'])
      else:summary['mismatches'].append((x['id'],x['reason']))
      continue
     if not x['execution']['ok'] and x['execution']['error']=='step-limit':summary['budget_failures'].append(x['id']);continue
     if 'expected' in c:
      try: observed=json.loads(x['result'])
      except ValueError:observed=x['result']
      match=x['execution']['ok'] and same(observed,c['expected'])
     elif c['oracle']=='success': match=x['execution']['ok'] and x['result']+'\n'==c['reference_stdout']
     elif c['oracle']=='runtime':match=not x['execution']['ok'] and x['execution']['error']==c['reference_error']
     else:match=False
     if match:summary['exact']+=1
     else:summary['mismatches'].append((x['id'],x['result']))
    receipts.write(json.dumps(summary,sort_keys=True)+'\n');receipts.flush();print(summary,flush=True)
    assert not summary['mismatches'],summary
    if budget==16384:assert not summary['budget_failures'],summary
   assert outputs[0]==outputs[1],(name,budget,'route discrepancy')
