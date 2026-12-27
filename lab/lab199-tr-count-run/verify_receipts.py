import pathlib as P,json,re,hashlib,collections as C,sys
root=P.Path(__file__).resolve().parent
f=root/'frozen'; e=root/'evidence'
def typed(a,b):
 if type(a)!=type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys() and all(typed(a[k],v) for k,v in b.items())
 if isinstance(a,list):return len(a)==len(b) and all(typed(x,y) for x,y in zip(a,b))
 return a==b
def diags(s):return tuple(re.findall(r'err\[([^]]+)\]',s))
def verify(groups):
 for group in groups:
  cases={x['id']:x for x in json.load(open(f/f'{group}.json'))}
  refs=C.defaultdict(dict); rs=C.Counter()
  for row in map(json.loads,open(e/f'{group}-reference.jsonl')):
   key=row['id']; route=row['route']; case=cases[key]; assert not route in refs[key] and route in ('default','forced')
   assert row['oracle']==case['oracle'] and typed(row['expected'],case['expected'])
   oracle=case['oracle']
   if oracle=='success':
    assert row['check_rc']==0 and row['rc']==0 and not row['stderr'] and typed(json.loads(row['stdout']),case['expected']),row
    rs['exact_success']+=1
   elif oracle=='refuse':
    assert row['check_rc']==2 and diags(row['check_stderr']) and 'rc' not in row,row
    rs['checker_refused']+=1
   elif oracle=='runtime':
    assert row['check_rc']==0 and row['rc']==3 and row['stdout']=='' and 'err: index-out-of-range: list index' in row['stderr'],row
    rs['runtime_exact']+=1
   elif oracle=='checker-observe':
    assert row['check_rc']==0 and 'rc' not in row,row
    rs['checker_only_accepted']+=1
   refs[key][route]=row
  assert set(refs)==set(cases)
  for key,rr in refs.items():
   assert set(rr)=={'default','forced'}
   a,b=rr['default'],rr['forced']; assert a['check_rc']==b['check_rc'] and diags(a['check_stderr'])==diags(b['check_stderr']) and a.get('rc')==b.get('rc') and a.get('stdout')==b.get('stdout') and diags(a.get('stderr',''))==diags(b.get('stderr',''))
  actual=(e/f'{group}-model-default.jsonl').read_bytes()
  assert actual==(e/f'{group}-model-forced.jsonl').read_bytes()
  assert not (e/f'{group}-model-default.stderr').read_bytes() and not (e/f'{group}-model-forced.stderr').read_bytes()
  rows=list(map(json.loads,actual.splitlines())); assert len(rows)==len(cases) and {x['id'] for x in rows}==set(cases)
  counts=C.Counter()
  for row in rows:
   case=cases[row['id']]
   if not row['admitted']:assert row['count']==0 and row['reason'] and not row['checked']; counts['refused:'+row['reason']]+=1
   else:
    assert row['count']>0 and not row['reason'] and row['checked']
    if case['oracle']=='success':
     assert typed(json.loads(row['result']),case['expected']),row
     counts['admitted_exact']+=1
    else:
     assert row['result']=='not-executed'
     counts['admitted_not_execution']+=1
  print(group,len(cases),'production routes',dict(rs),'baseline',dict(counts))
if __name__=='__main__':verify(sys.argv[1:] or ['family','features','supplemental'])
