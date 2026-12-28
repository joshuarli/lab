"""Independent, read-only fixed-shape follow-up receipt audit. No XSH or artifact execution."""
from pathlib import Path
import json,hashlib,sys,re,zipfile,io
R=Path(sys.argv[1]);P=R.parent/'singularity203-private'; F=R/'frozen';E=R/'evidence';A=P/'amendment2';sha=lambda b:hashlib.sha256(b).hexdigest()
def uniq(pairs):
 d={}
 for k,v in pairs:
  assert k not in d,k;d[k]=v
 return d
def dec(s):return json.loads(s,object_pairs_hook=uniq,parse_constant=lambda k: (_ for _ in ()).throw(ValueError(k)))
def eq(x,y):
 return type(x)is type(y) and (set(x)==set(y) and all(eq(x[k],y[k]) for k in x) if isinstance(x,dict) else len(x)==len(y) and all(eq(a,b) for a,b in zip(x,y)) if isinstance(x,list) else x==y)
def verify_manifest(root,file):
 rows=(root/file).read_text().splitlines()
 for ln in rows:
  h,n=ln.split('  ',1); assert sha((root/n).read_bytes())==h,(file,n)
 print(file,len(rows),sha((root/file).read_bytes()))
for n in ('INPUTS.sha256','EVIDENCE.sha256'):verify_manifest(R,n)
for n in ('INPUTS.sha256','amendment/INPUTS.sha256','amendment/original-receipts.sha256','amendment2/INPUTS.sha256','amendment2/prior-amendment-receipts.sha256'):verify_manifest(P,n)
assert (A/'evidence/resume.exit').read_text().strip()=='1' and (A/'evidence/incumbent-stage.xsh.check.exit').read_text().strip()=='2'; old_diags=[dec(l) for l in (A/'evidence/incumbent-stage.xsh.check.stdout').read_bytes().splitlines()];assert len(old_diags)==4 and all(d['severity']=='error' for d in old_diags)
print('original partial retained', [d['code'] for d in old_diags]); assert not (A/'evidence/incumbent-one-sided-stage.xsh.check.exit').exists()
assert (F/'cases.json').read_bytes()==(A/'actual-work/incumbent-cases.json').read_bytes()
for n in ('incumbent-stage','incumbent-one-sided-stage'):
 prior=(P/'frozen'/f'{n}.xsh').read_text(); current=(F/f'{n}.xsh').read_text();old='  print json.encode({staged:, combined: attach(staged, case.qualification)})?\n'; new='  let combined = attach(staged, case.qualification)\n  print json.encode({staged: staged, combined: combined})?\n';assert prior.count(old)==1 and current==prior.replace(old,new)
 if n=='incumbent-stage':
  decl={k:re.findall(r'([a-z_0-9]+):\s*(?:Str|Int|Bool)',v) for k,v in re.findall(r'^type (\w+) = \{([^}]+)\}',current,re.M)}
  a=re.search(r'pure stage.*?\n\}',current,re.S).group(); b=re.search(r'pure attach.*?\n\}',current,re.S).group(); counts=[len(re.findall(r'\b[a-z_0-9]+:\s*\w+\.\w+',t)) for t in [a,b]]; assert counts==[7,11] and len(decl['Staged'])==7 and len(decl['Combined'])==11
  print(n,'explicit output declarations',len(decl['Staged']),len(decl['Combined']),'named field assignments',counts,'one stage/attach definition/site each')
 else:
  a,b=[x for x in current.splitlines() if x.startswith('pure ')]; assert '{...source,' in a and '{...staged,' in b; counts=[len(re.findall(r'\b[a-z_0-9]+:\s*\w+\.\w+',t)) for t in [a,b]];assert counts==[3,4] and 'type Staged =' not in current and 'type Combined =' not in current
  print(n,'explicit output declarations 0 0; leading spread 1 each; named incoming assignments',counts,'one stage/attach definition/site each')
print('exact changed observer only; fixed-shape named field counts not physical copies')
cases=dec((F/'cases.json').read_bytes()); expected=dec((F/'expected.json').read_bytes()); stage=dec((A/'evidence/stage-observations.json').read_bytes()); assert len(cases)==len(expected)==len(stage)==2
ci=(A/'evidence/ci.default.stdout').read_bytes();assert ci==(A/'evidence/ci.forced.stdout').read_bytes(); cirows=[dec(l) for l in ci.splitlines()]
oracle=[]
for i,c in enumerate(cases):
 d=A/'actual-work'/f'stage-{i}-default'; e=A/'actual-work'/f'stage-{i}-forced'
 for fn in ('assets/SHA256SUMS','assets/buildlib-xsh.zip','promotion-receipt.txt','xsh-library.lock'):assert (d/fn).read_bytes()==(e/fn).read_bytes()
 archive=(d/'assets/buildlib-xsh.zip').read_bytes(); lock=(d/'xsh-library.lock').read_bytes(); assert len(archive)==148
 rev=(A/'evidence'/f'git-revision-{i}.stdout').read_text().strip(); obj=(A/'evidence'/f'git-object-{i}.stdout').read_bytes(); assert hashlib.sha1(f'commit {len(obj)}\0'.encode()+obj).hexdigest()==rev
 module=(A/'evidence'/f'git-module-{i}.stdout').read_bytes();
 with zipfile.ZipFile(io.BytesIO(archive),'r') as z:
  assert z.namelist()==['tool_cache.xsh'] and z.read('tool_cache.xsh')==module
 # Derive data from actual staged text receipt, independently bind to local archived bytes and local commit.
 rec={}
 for line in (d/'promotion-receipt.txt').read_text().splitlines():
  k,v=line.split(' ',1);assert k not in rec;rec[k]=int(v) if k=='archive_bytes' else v
 assert rec['state']=='staged-only' and rec['source_revision']==rev and rec['release_tag']=='release-'+rev and rec['archive_url'].endswith('/'+rec['release_tag']+'/buildlib-xsh.zip') and rec['archive_bytes']==len(archive) and rec['archive_sha256']==sha(archive) and rec['library_lock_sha256']==sha(lock)
 assert (d/'assets/SHA256SUMS').read_text().split()==[sha(archive),'buildlib-xsh.zip']; ll=lock.decode().splitlines(); assert f'module tool_cache.xsh {sha(module)}' in ll and f'archive {rec["archive_url"]} {len(archive)} {sha(archive)}' in ll
 assert eq(stage[i]['receipt'],rec) and stage[i]['independent_artifact']=={'source_revision':rev,'archive_bytes':len(archive),'archive_sha256':sha(archive),'library_lock_sha256':sha(lock)}
 green=[x for x in cirows if x['id']==f'{i}-green'];assert len(green)==1 and green[0]['ok'] is True and green[0]['eligible'] is True and green[0]['revision']==rev
 sr={k:rec[k] for k in ('source_revision','release_tag','archive_url','state')}; ar={k:rec[k] for k in ('archive_bytes','archive_sha256','library_lock_sha256')}; q={'qualified_revision':rev,'qualified_archive_sha256':sha(archive),'qualified_lock_sha256':sha(lock),'qualified':True};assert not (sr.keys()&ar.keys() or sr.keys()&q.keys() or ar.keys()&q.keys());assert eq(c,{'source':sr,'artifact':ar,'qualification':q})
 out={'staged':rec,'combined':rec|q};assert eq(expected[i],out);oracle.append(out);print('local stage',i,'commit',rev,'archive',sha(archive),'lock',sha(lock),'module',sha(module),'exact keys',len(rec),len(rec|q))
assert (E/'controller.exit').read_text().strip()=='0'; outcomes=dec((E/'outcomes.json').read_bytes()); all_raw=[]
for n in ('xsh','xsht'):
 assert (E/(n+'.version.exit')).read_text().strip()=='0' and b'1e120b4f4ded33c6279bcdfa881cb00241e5298c' in (E/(n+'.version.stdout')).read_bytes()+(E/(n+'.version.stderr')).read_bytes()
for n,result in zip(('incumbent-stage','incumbent-one-sided-stage'),outcomes):
 assert result['name']==n and result['checker_rc']==0 and result['admitted'] is result['executed'] is result['route_bytes_equal'] is True and result['disposition']=='qualified'
 assert (E/(n+'.check.exit')).read_text().strip()=='0' and not (E/(n+'.check.stdout')).read_bytes() and re.fullmatch(rb'xsht check: [^\n]+\n',(E/(n+'.check.stderr')).read_bytes())
 for route,arm in zip(('default','forced'),result['arms']):
  pref=f'{n}.{route}';b=(E/(pref+'.stdout')).read_bytes(); err=(E/(pref+'.stderr')).read_bytes(); assert (E/(pref+'.exit')).read_text().strip()=='0' and not err; x=[dec(z) for z in b.splitlines()];assert len(x)==2 and eq(x,oracle);assert arm['route']==route and arm['rc']==0 and arm['stdout_sha']==sha(b) and arm['stderr_sha']==sha(err) and arm['typed_exact'] is arm['qualified'] is True; all_raw.append(b)
assert len(all_raw)==4 and all(b==all_raw[0] for b in all_raw);print('PASS both checker0 + 4 actual runtime routes x2 rows strict typed duplicate-key-checked JSON; identical',len(all_raw[0]),sha(all_raw[0]))
