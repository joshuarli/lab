import pathlib,json,hashlib
p=pathlib.Path('.')
expectedhash='a6dddd1db20f0a0fd5a2f099e681b59ace51ac3d3fd854b9a11447c755964387'
raw=(p/'default.jsonl').read_bytes()
assert hashlib.sha256(raw).hexdigest()==expectedhash
for n in ['forced','stats-a1','stats-a2','profile']:
 assert (p/(n+'.jsonl')).read_bytes()==raw
 assert (p/(n+'.err')).read_bytes()==b''
assert (p/'default.err').read_bytes()==b''
a,b=[json.loads((p/f'stats-a{i}.json').read_text()) for i in (1,2)]
expected={'live_bytes':89902,'peak_bytes':1720316,'alloc_count':76276,'alloc_bytes':19402968}
assert a['execution']==b['execution']==expected
assert a['status']==b['status']==0
profile=json.loads((p/'profile-path-normalized.json').read_text())
assert profile['complete'] and profile['execution_status']==0
assert not profile['completeness']['dropped'] and not profile['completeness']['omitted_path_calls']
sites=profile['sites']
fid=next(i for i,x in enumerate(sites) if x['name']=='fill_table')
f=sites[fid]
children=[sites[e['callee']] for e in profile['edges'] if e['caller']==fid]
assert f['calls']==3 and f['alloc_bytes']==14063146 and f['alloc_count']==56979
assert {c['name'] for c in children}=={'of','word_and'}
h=next(c for c in children if c['name']=='of')
assert h['calls']==2076 and h['alloc_bytes']==13615608 and h['alloc_count']==56785
res=[f[m]-sum(c[m] for c in children) for m in ['alloc_bytes','alloc_count']]
assert res==[447538,194]
assert res[0]/expected['alloc_bytes']<.05 and res[1]/expected['alloc_count']<.05
if (p/'cases.json').exists():
 cases=json.loads((p/'cases.json').read_text())
 rows=[json.loads(x) for x in raw.decode().splitlines()]
 assert len(cases)==len(rows)==3
 for x,y in zip(rows,cases):assert x['tag']==y['tag'] and x['result']==y['expected']
 print('independent complete oracle exact on regenerated source data')
print('paired outputs, runtime stats, complete direct-child attribution and materiality rejection exact')
