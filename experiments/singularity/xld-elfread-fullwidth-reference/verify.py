"""Read-only verification of published metadata and independent value oracle."""
from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent
read=lambda f:(P/f).read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
def manifest(name):
 return dict((f,h) for h,f in (line.split('  ') for line in read(name).decode().splitlines()))
M=manifest('INPUTS.sha256');assert len(M)==10
for f,h in M.items():assert sha(read(f))==h,f
for f,git in [('frozen/kernels.xsh','e743069c172cc58937c481c9d67d1c02647790a4'),('frozen/parity.rs','056218d46ae958f9422cc5848d036036881ffb87')]:
 b=read(f);assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==git
owner=read('frozen/kernels.xsh').decode()
assert read('fullwidth.xsh').decode().startswith(owner[owner.index('pure u64('):owner.index('pure elfread(')])
cases=json.loads(read('CASES.json'));assert len(cases)==20 and len({x[0] for x in cases})==20
# Independent int.from_bytes (different from the original arithmetic weighted sum).
def value(data,at):
 if at<0 or at+8>len(data):return -1
 return int.from_bytes(bytes(data[at:at+8]),'little',signed=True)
expected={}
for seed in (1,19):
 d=[(i*37+seed*11)%256 for i in range(23)]
 cases1=[(name,value(data,at)) for name,data,at in cases]+[(f'vary-{at}',value(d,at)) for at in range(-1,25)]
 expected[seed]=''.join(f'{n} {v}\n' for n,v in cases1).encode()
 assert len(cases1)==46 and expected[seed]==read(f'EXPECTED-{seed}.txt')
R=manifest('RECEIPTS.sha256')
for f in ('controller.exit','controller.stderr','controller.stdout'):assert sha(read(f))==R[f]
assert read('controller.exit')==b'0\n' and not read('controller.stderr')
rows=[json.loads(l) for l in read('evidence/normalized-receipts.jsonl').splitlines()]
D={r['id']:r for r in rows};assert len(rows)==len(D)==9
assert set(D)=={f'{route}.{s}' for route in ('default','forced') for s in ('check','1','19')}|{'rust.compile','rust.1','rust.19'}
for label,r in D.items():
 assert r['rc']==0 and r['original_json_sha256']==R[f'evidence/{label}.json']
 for st in ('stdout','stderr'):
  f=f'evidence/{label}.{st}';raw=read(f)
  assert raw==r[st].encode() and sha(raw)==R[f]==r[st+'_sha256']
 # No private path prefix; exact logical aliases validated below.
for route in ('default','forced'):
 env={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
 if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
 r=D[f'{route}.check']
 assert r['command']==['@PINNED_XSH@/xsht','check','@PACKET@/fullwidth.xsh'] and r['env']==env
 assert not r['stdout'] and r['stderr'].startswith('xsht check: 1 file in ')
 for seed in (1,19):
  r=D[f'{route}.{seed}']
  assert r['command']==['@PINNED_XSH@/xsh','@PACKET@/fullwidth.xsh','--',str(seed)] and r['env']==env
  assert r['stdout'].encode()==expected[seed] and not r['stderr']
env={'PATH':'/usr/bin:/bin','LD_LIBRARY_PATH':'@LOCAL_RUST@/lib'}
r=D['rust.compile']
assert r['command']==['@LOCAL_RUST@/bin/rustc','-O','-C','overflow-checks=yes','--edition=2021','--target','x86_64-unknown-linux-gnu','@PACKET@/fullwidth.rs','-o','@PACKET@/evidence/fullwidth-local-gnu'] and r['env']==env and not r['stdout'] and not r['stderr']
for seed in (1,19):
 r=D[f'rust.{seed}']
 assert r['command']==['@PACKET@/evidence/fullwidth-local-gnu',str(seed)] and r['env']==env
 assert r['stdout'].encode()==expected[seed] and not r['stderr']
label,size,h=read('ARTIFACTS.tsv').decode().splitlines()[1].split('\t')
assert label=='fullwidth-local-gnu' and int(size)==4616336 and h==R['evidence/fullwidth-local-gnu']
assert not (P/'evidence/fullwidth-local-gnu').exists()
print('PASS: 9 receipts, 2 checker + 4 ordinary + 1 compile + 2 Rust; 276 exact observed result rows')
