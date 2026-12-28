"""Metadata/wire oracle verifier; no process or product/compiler execution."""
from pathlib import Path
import hashlib,json,bisect
P=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda f:(P/f).read_bytes()
def manifest(name):
 return dict((f,h) for h,f in (line.split('  ') for line in read(name).decode().splitlines()))
for f,h in manifest('PROSPECTIVE.sha256').items():
 if f.startswith('frozen/experiments/native-lex/'):
  assert not (P/f).exists() # deliberately not copied; exact public Git IDs in SOURCE.tsv
 else: assert sha(read(f))==h,f
for f,h in manifest('CONTROLS.sha256').items():assert sha(read(f))==h,f
for f,h in manifest('ordinary-reference/INPUTS.sha256').items():assert sha(read('ordinary-reference/'+f))==h,f
for l in read('SOURCE.tsv').decode().splitlines():
 repo,commit,f,git=l.split()
 if repo=='xld':
  b=read('frozen/'+f)
  assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==git
oracle=json.loads(read('prospective/VARYING-ORACLE.json'))
assert len(oracle)==18
for row in oracle:
 s,n,k=row['seed'],row['blocks'],row['kernel']
 assert s in (1,6) and n in (4,256,2048) and k in ('search','listsum','merge')
 # Independently derive from sorted arithmetic progressions, not language/kernel code.
 # For search each target below first start still returns 0.
 vals=[(s+j)%8 for j in range(4)]
 if k=='search':
  per=[sum(max(0,((i*37)%4096-shift)//16) for i in range(4096)) for shift in vals]
  visits=4096
 elif k=='listsum':
  per=[64*(47*(255*256//2)+3*shift*256) for shift in vals]
  visits=64*256
 else:
  per=[64*(32*(255*256//2)+256*(2*shift+8)) for shift in vals]
  visits=64*512
 assert row['expected_stdout']==str(sum(per[(s+b)%4] for b in range(n)))+'\n'
 assert row['logical_visits']==n*visits
assert len({(x['kernel'],x['seed'],x['blocks']) for x in oracle})==18
M=manifest('ordinary-reference/RECEIPTS.sha256')
rows=[json.loads(x) for x in read('ordinary-reference/normalized-receipts.jsonl').splitlines()]
D={r['id']:r for r in rows};assert len(rows)==len(D)==47
for label,r in D.items():
 assert r['original_json_sha256']==M['evidence/'+label+'.json'],label
 for st in ('stdout','stderr'):
  assert r[st+'_sha256']==M['evidence/'+label+'.'+st],label
  assert r['normalized_'+st+'_sha256']==sha(r[st].encode()),label
  if '@' not in r[st]:
   assert r[st+'_sha256']==r['normalized_'+st+'_sha256'],label
 for k in ('command','env','stdout','stderr'):
  txt=json.dumps(r[k])
  assert '/workspace/' not in txt and '/home/agent/' not in txt,label
for name in ('controller.stdout','controller.stderr','controller.exit'):
 assert sha(read('ordinary-reference/'+name))==M[name]
assert read('ordinary-reference/controller.exit')==b'0\n'
assert read('ordinary-reference/controller.stderr')==b''
checks=[r for k,r in D.items() if k.endswith('.check')]
assert len(checks)==10
for r in checks:
 assert r['command'][0:2]==['@PINNED_XSH@/xsht','check']
 assert r['rc']==0 and not r['stdout'] and r['stderr'].startswith('xsht check: 1 file in ')
expected={
 'success':(0,'11 33 91 7\n',None,None),
 **{f'fault-{j}':(3,'','index-out-of-range: list index','2:3-2:16') for j in range(5)},
 'order-base':(3,'','index-out-of-range: list index','2:3-2:12'),
 'order-index':(3,'','division-by-zero: division by zero','5:10-5:15'),
 'shortcircuit':(0,'false true true false\n',None,None)}
for x in oracle:
 if x['blocks']==4:expected[f"vary-{x['kernel']}-{x['seed']}"]=(0,x['expected_stdout'],None,None)
assert len(expected)==15
for label,(rc,out,kind,span) in expected.items():
 a,b=(D[label+'.'+route+'.run'] for route in ('default','forced'))
 for r in (a,b):
  assert r['command'][0]=='@PINNED_XSH@/xsh' and r['command'][2]=='--'
  assert r['rc']==rc and r['stdout']==out
  if rc==3:assert 'err: '+kind in r['stderr'] and r['command'][1]+':'+span in r['stderr']
  else:assert not r['stderr']
  assert r['env']['XSH_PREPARED_CACHE']=='off'
 assert 'XSH_INTERNAL_TEST_FORCE_FRAMES' not in a['env']
 assert b['env']['XSH_INTERNAL_TEST_FORCE_FRAMES']=='1'
 for k in ('stdout','stderr','rc','command','stdout_sha256','stderr_sha256'):assert a[k]==b[k]
r=D['rust.compile'];assert r['rc']==0 and not r['stdout'] and not r['stderr']
assert r['command']==['@LOCAL_RUST@/bin/rustc','-O','-C','overflow-checks=yes','--target','x86_64-unknown-linux-gnu','-A','dead_code','@PACKET@/prospective/varying.rs','-o','@PACKET@/ordinary-reference/evidence/varying-local-gnu']
for x in oracle:
 if x['blocks']==4:
  r=D[f"rust.{x['kernel']}.{x['seed']}"]
  assert r['rc']==0 and r['stdout']==x['expected_stdout'] and not r['stderr']
  assert r['command']==['@PACKET@/ordinary-reference/evidence/varying-local-gnu',x['kernel'],'4',str(x['seed'])]
print('PASS metadata: 47 receipts; 10 checker + 30 ordinary + 1 Rust compile + 6 Rust functional; 18 mathematical oracle rows')
