"""Verify both preserved receipts and independent structural oracle, no replay."""
from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent
read=lambda f:(P/f).read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
def manifest(f):
 return dict((k,h) for h,k in (l.split('  ') for l in read(f).decode().splitlines()))
A=manifest('original/INPUTS.sha256');B=manifest('corrected/INPUTS.sha256')
assert read('ORIGINAL-INPUTS.sha256')==read('original/INPUTS.sha256')
assert read('ORIGINAL-RECEIPTS.sha256')==read('original/RECEIPTS.sha256')
for f,h in A.items():assert sha(read(f))==h==B[f]
for f,h in B.items():assert sha(read(f))==h
for f,h in manifest('RUNNER.sha256').items():assert sha(read(f))==h
assert set(B)-set(A)=={'xsht-config.ini','DERIVATIVE.md','ORIGINAL-INPUTS.sha256','ORIGINAL-RECEIPTS.sha256'}
for f,g in [('src/demangle/cpp.xsh','0d61b024b3045d4caa465647ff95e3d776224470'),('src/demangle/rust.xsh','edcd3622d47f65a943c3fb35dc119a027f3c6912'),('src/demangle/demangle.xsh','582205d0fa35f9872f9de7a916e01760e9f92160'),('prior/demangle_test.xsh','90b312f91ecbd46ce44915894b1055273b312039'),('prior/names.tsv','704623cfdc2ccbe28b6f291ec8bb0ce8a09f0ee5'),('xsht-config.ini','7c942deb08a4385fea4861dabb78acb69b861005')]:
 b=read(f);assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==g
cases=json.loads(read('CASES.json'));assert len(cases)==13 and len({x['label'] for x in cases})==13
# Separately reconstruct both source families from guard depth, not the
# fixture generator or receipt.
limit=256-2
def cpp(n):return '_Z1f'+'P'*n+'i'
def rust(n):return '_RIC1a'+'P'*n+'hE'
def ctype(n):return 'int'+'*'*n
def rtype(n):return '*const '*n+'u8'
exp={}
for family,make,show,open_,close in [('cpp',cpp,ctype,'f(',')'),('rust',rust,rtype,'a::<','>')]:
 for n in (253,254,255):
  s=make(n);exp[f'{family}-depth-{n}']=(s,open_+show(n)+close if n<=limit else s,True,family=='rust')
 if family=='cpp':
  sibling=lambda n:cpp(limit)+'P'*n+'i'
 else:
  sibling=lambda n:rust(limit)[:-1]+'P'*n+'hE'
 exp[f'{family}-sibling-254']=(sibling(limit),open_+show(limit)+', '+show(limit)+close,True,family=='rust')
 exp[f'{family}-second-refused']=(sibling(limit+1),sibling(limit+1),True,family=='rust')
 exp[f'disabled-{family}']=(make(limit),make(limit),False,family=='rust')
exp['cpp-iterative-qualifiers']=('_Z1f'+'K'*300+'i','f(int'+' const'*300+')',True,False)
assert len(exp)==13
out=b''
for c in cases:
 x=exp[c['label']];assert (c['input'],c['expected'],c['enabled'],c['rust'])==x
 out+=(c['label']+'\t'+x[1]+'\n').encode()
assert out==read('EXPECTED.txt')==read('corrected/evidence/ordinary.stdout')
rows=json.loads(read('NORMALIZATION.json'));D={r['path']:r for r in rows}
assert len(D)==len(rows)==12
for role,rc,ctrl,alias in [('original',2,1,'@ORIGINAL@'),('corrected',0,0,'@CORRECTED@')]:
 R=manifest(role+'/RECEIPTS.sha256')
 assert len(R)==6
 for f,h in R.items():
  key=role+'/'+f;r=D[key];b=read(key)
  assert r['original_sha256']==h and r['normalized_sha256']==sha(b) and r['normalized_bytes']==len(b)
  assert set(r['replacements'])<={alias,'@PINNED_XSH@'}
  for a,n in r['replacements'].items():assert b.count(a.encode())==n
  if not r['replacements']:assert r['original_sha256']==r['normalized_sha256'] and r['original_bytes']==len(b)
 cmd=json.loads(read(role+'/evidence/ordinary.json'))
 assert cmd['rc']==rc and cmd['command']==['@PINNED_XSH@/xsh',alias+'/probe.xsh']
 assert cmd['env']=={'PATH':'/usr/bin:/bin','XSH_PREPARED_CACHE':'off'}
 for stream in ('stdout','stderr'):
  raw=read(role+'/evidence/ordinary.'+stream);assert raw==cmd[stream].encode() and cmd[stream+'_sha256']==R['evidence/ordinary.'+stream]
 assert read(role+'/controller.exit')==f'{ctrl}\n'.encode()
 if role=='original':
  assert not cmd['stdout'] and 'err[check.unknown-module]' in cmd['stderr'] and alias+'/src/demangle/src/demangle/cpp.xsh' in cmd['stderr'] and alias+'/src/demangle/src/demangle/rust.xsh' in cmd['stderr']
 else:assert cmd['stdout'].encode()==out and not cmd['stderr'] and not read(role+'/controller.stderr')
print('PASS: 13 exact corrected ordinary rows; original checker failure preserved; all 12 normalized/hash receipts')
