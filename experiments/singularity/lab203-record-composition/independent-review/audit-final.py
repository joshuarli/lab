from pathlib import Path
import json,hashlib,zipfile,itertools,re,collections
p=Path(__file__).resolve().parent.parent/'singularity203-private'
e=p/'evidence'; a=p/'amendment'; b=p/'amendment2'; z=b/'evidence'; w=b/'actual-work'; f=p/'frozen'
def sha(x):return hashlib.sha256(x).hexdigest()
def raw(x):return x.read_bytes()
def js(x):return json.loads(raw(x))
def lines(x):return [json.loads(s) for s in raw(x).splitlines()]
def manifest(x):
 rows=x.read_text().splitlines()
 for row in rows:
  h,n=row.split('  ',1);assert sha(raw(p/n))==h,n
 return len(rows)
for m in [p/'INPUTS.sha256',a/'INPUTS.sha256',a/'original-receipts.sha256',b/'INPUTS.sha256',b/'prior-amendment-receipts.sha256']:
 print(m.relative_to(p),manifest(m),sha(raw(m)))
def outcome(d,name):return int((d/(name+'.exit')).read_text()),raw(d/(name+'.stdout')),raw(d/(name+'.stderr'))
def diag(s):return {j['code'] for j in map(json.loads,s.splitlines())}
# Only the eight listed printing fixes and one isolated downstream observer.
changed=[]
for x in sorted((p/'actual-controls').glob('*')):
 y=a/'actual-controls'/x.name
 if raw(x)==raw(y):continue
 changed.append(x.name)
 if x.name=='literal-disjoint.xsh':assert y.read_text()==x.read_text().replace('print result.a + result.b','print (result.a + result.b)')
 else:assert y.read_text()==re.sub(r'(?m)^print (?=[a-z]+\.)','print $',x.read_text())
assert len(changed)==8
assert (b/'two-independent-generic-isolated.xsh').read_text()==(a/'actual-controls/two-independent-generic.xsh').read_text().replace('let result =','let _ =').split('\nprint ')[0]+'\n'
# Validate all retained rows against original frozen oracle and raw logs.
summary=js(z/'ordinary.json');cases=js(p/'actual-controls/cases.json')
assert [x['id'] for x in summary]==[x['id'] for x in cases]
counts=collections.Counter()
for c,j in zip(cases,summary):
 d=e if j.get('retained_original') else a/'evidence' if j.get('retained_amendment1') else z
 n='ordinary-'+c['id']+('-isolated' if j.get('superseding_isolated_witness') else '')
 rc,std,err=outcome(d,n+'.check')
 if c['check']:
  assert rc==2 and diag(std) and diag(std)<=set(c['check']) and not j['executed']
  assert not list(d.glob(n+'.default.*')) and not list(d.glob(n+'.forced.*'))
  counts['checker refusals']+=1
 else:
  assert rc==0 and not std and j['executed']
  for route,arm in zip(('default','forced'),j['arms']):
   rv,o,s=outcome(d,n+'.'+route)
   assert rv==c['status'] and o==c['stdout'].encode()
   assert c['stderr'].encode() in s if c['stderr'] else not s
   assert sha(o)==arm['stdout_sha'] and sha(s)==arm['stderr_sha'] and rv==arm['rc']
   counts['actual route runs']+=1
print('ordinary',counts)
# Actual manifest input bytes and actual module copies.
for x in (w/'modules').glob('*.xsh'):
 origin=p/'source/buildlib'/x.name if (p/'source/buildlib'/x.name).exists() else f/x.name
 assert raw(origin)==raw(x),x
for n in ('package_xsh.xsh','stage_xsh_release.xsh'):
 assert raw(w/'fixture-repo/scripts'/n)==raw(p/'source/buildlib'/n)
def sorted_recursive(v):
 if isinstance(v,dict):return {k:sorted_recursive(v[k]) for k in sorted(v)}
 if isinstance(v,list):return list(map(sorted_recursive,v))
 return v
r1,o1,s1=outcome(z,'manifest.default');r2,o2,s2=outcome(z,'manifest.forced')
assert r1==r2==0 and not s1 and not s2 and o1==o2
assert outcome(z,'manifest.check')[0]==0
cases=js(f/'manifest-cases.json');acts=lines(z/'manifest.default.stdout')
assert len(acts)==len(cases)==8
for c,j in zip(cases,acts):
 base=dict(schema_version=1,product=c['product'],version=c['version'],target=c['target'],source_revision=c['revision'],sources_lock_sha256=c['lock_sha'])
 d=json.loads(c['extra']);overlap=set(base)&set(d)
 assert j['id']==c['id']
 if overlap:assert not j['ok'] and all(k in j['error'] for k in overlap)
 else:assert j['ok'] and j['text']==json.dumps(base|sorted_recursive(d),indent=2,ensure_ascii=True)+'\n'
print('manifest 8*2',sha(o1))
# Independent local stage identity from raw Git commit and actual ZIP/member bytes.
fixture=js(f/'git-fixture.json');stages=js(z/'stage-observations.json');revs=[];zip_digests=[]
assert raw(w/'fixture-repo/src/buildlib/xsh/tool_cache.xsh')==fixture['dirty'].encode()
for i,key in enumerate(('first','second')):
 rev=outcome(z,f'git-revision-{i}')[1].decode().strip();commit=outcome(z,f'git-object-{i}')[1]
 assert hashlib.sha1(b'commit '+str(len(commit)).encode()+b'\x00'+commit).hexdigest()==rev
 assert outcome(z,f'git-module-{i}')[1]==fixture[key].encode()
 revs.append(rev);arms=[]
 for route in ('default','forced'):
  assert outcome(z,f'stage-{i}.{route}')==(0,b'',b'')
  s=w/f'stage-{i}-{route}'; archive=raw(s/'assets/buildlib-xsh.zip');lock=raw(s/'xsh-library.lock')
  with zipfile.ZipFile(s/'assets/buildlib-xsh.zip') as zf:
   assert zf.namelist()==[fixture['module_name']] and zf.testzip() is None and zf.read(fixture['module_name'])==fixture[key].encode()
  tag='release-'+rev;url='https://github.com/laputa-systems/buildlib/releases/download/'+tag+'/buildlib-xsh.zip'
  receipt=dict(state='staged-only',source_revision=rev,release_tag=tag,archive_url=url,archive_bytes=len(archive),archive_sha256=sha(archive),library_lock_sha256=sha(lock))
  assert raw(s/'promotion-receipt.txt')==''.join(f'{k} {v}\n' for k,v in receipt.items()).encode()
  assert raw(s/'assets/SHA256SUMS')==f'{sha(archive)}  buildlib-xsh.zip\n'.encode()
  assert lock==('\n'.join(fixture['runtime_rows']+[f'archive {url} {len(archive)} {sha(archive)}',f'module {fixture["module_name"]} {sha(fixture[key].encode())}'])+'\n').encode()
  assert receipt==stages[i]['receipt']
  assert stages[i]['independent_artifact']=={k:receipt[k] for k in ('source_revision','archive_bytes','archive_sha256','library_lock_sha256')}
  arms.append((archive,lock,receipt))
 assert arms[0]==arms[1]
 zip_digests.append(sha(arms[0][0]));rc,out,err=outcome(z,f'stage-{i}.occupied');assert rc==1 and not out and b'output already exists' in err
 print('stage',rev,len(arms[0][0]),sha(arms[0][0]),sha(arms[0][1]))
assert len(set(revs))==len(set(zip_digests))==2
rc,out,err=outcome(z,'stage-invalid-revision');assert rc==1 and not out and b'source revision must be a full commit SHA' in err and not (w/'bad-stage').exists()
# CI decision inputs are synthetic local; evaluate rubric directly, not invoke actual code.
c1,o1,s1=outcome(z,'ci.default');c2,o2,s2=outcome(z,'ci.forced');assert c1==c2==0 and not s1 and not s2 and o1==o2
assert outcome(z,'ci.check')[0]==0
cases=js(w/'ci-cases.json');acts=lines(z/'ci.default.stdout');assert len(cases)==len(acts)==12
for c,j in zip(cases,acts):
 assert c['id']==j['id'] and c['revision']==j['revision'] and c['revision'] in revs
 eligible=c['include'] and c['revision']==c['run_sha'] and c['status']=='completed' and c['conclusion']=='success' and not c['tag_exists']
 red=c['include'] and c['revision']==c['run_sha'] and c['status']=='completed' and c['conclusion']=='failure' and not c['tag_exists']
 assert j['eligible']==eligible and j['ok']==(not red)
print('CI local inputs 12*2',sha(o1))
# Verify local predicate receipt result matrix and scope; no mutated inputs executed in this audit.
prom=js(z/'typed-promotion.json'); assert len(prom)==52
expect={}
for code,names in {
 'missing-or-bad-qualified-shape':['unqualified','wrong-qualifier-type','wrong-size-type'],
 'no-independent-artifact-check':['forged-qualified-no-observer'],
 'no-independent-ci-check':['forged-qualified-no-ci'],
 'staged-fields-mismatch':['wrong-staged-revision','stale-staged-digest','stale-staged-lock','stale-staged-size'],
 'receipt-binding-mismatch':['wrong-qualified-revision','wrong-qualified-archive','wrong-qualified-lock'],
 'artifact-observer-mismatch':['changed-archive-same-size','changed-archive-size','changed-lock-same-size','another-artifact'],
 'ci-mismatch':['wrong-expected-revision','wrong-ci-revision','red-ci','pending-ci','existing-tag'],
 'not-staged-qualified':['false-qualifier','wrong-stage-state'],
 'staged-location-mismatch':['wrong-tag','wrong-url'],
 }.items():
 for n in names:expect[n]=[False,code]
assert len(expect)==25
for i in range(2):
 by={j['case'].partition('-')[2]:j for j in prom if j['case'].startswith(str(i)+'-')}
 good=by.pop('qualified');assert good['result']==[True,'exact-owned-local-witness'] and good['shape']['exact']
 assert len(good['shape']['fields'])==11
 assert {n:j['result'] for n,j in by.items()}==expect
print('local predicate receipts 2 positive 50 negative',sha(raw(z/'typed-promotion.json')))
# Finite-model counts and documented alternative detection counters, no replay.
m=js(e/'model.json');assert int((e/'model.exit').read_text())==0 and not raw(e/'model.stderr')
rows=list(itertools.product(range(5),repeat=3));disjoint=sum(all(x==0 or y==0 for x,y in zip(l,r)) for l in rows for r in rows)
assert disjoint==729
for family in ('compose','forward'):
 assert m['counts'][family+'_total']==len(rows)**2 and m['counts'][family+'_accepted']==disjoint and m['counts'][family+'_refused']==len(rows)**2-disjoint
assert m['counts']['ordered_overlap']==len(rows)**2-disjoint and len(m['oracle_mutation_detections'])==9 and all(v>0 for v in m['oracle_mutation_detections'].values())
print('finite model raw',sha(raw(e/'model.json')),m['counts'])
rc,out,err=outcome(z,'incumbent-stage.xsh.check')
assert rc==2 and diag(out)=={'parse.expected-expression','parse.expected-token'}
assert not list(z.glob('incumbent-stage.xsh.default.*')) and not list(z.glob('incumbent-stage.xsh.forced.*')) and not list(z.glob('incumbent-one-sided-stage.xsh.*')) and not (z/'incumbent.json').exists()
assert int((z/'resume.exit').read_text())==1
print('incumbent HELD',sha(out))
