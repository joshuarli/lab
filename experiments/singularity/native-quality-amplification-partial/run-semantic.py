from pathlib import Path
import hashlib, json, os, re, resource, shutil, subprocess, sys, time
p=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
for mf in ('FROZEN.sha256','AMENDMENT1.sha256','ORACLE-RECEIPTS.sha256','SEMANTIC.sha256'):
    for line in (p/mf).read_text().splitlines():
        h,f=line.split('  ',1)
        assert sha((p/f).read_bytes())==h,(mf,f)
for lang,original,wrapper,semantic,marker,h in [
    ('xsh','original-kernels.xsh','wrapper.xsh','semantic.xsh',b'proc main() {','e743069c172cc58937c481c9d67d1c02647790a4'),
    ('rust','original-parity.rs','wrapper.rs','semantic.rs',b'fn main() {','056218d46ae958f9422cc5848d036036881ffb87')]:
    raw=(p/original).read_bytes()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==h
    assert raw.count(marker)==1 and (p/semantic).read_bytes()==raw[:raw.index(marker)]+(p/wrapper).read_bytes()
want=json.loads((p/'ORACLE-EXPECTED.json').read_text())
assert (p/'ORACLE.exit').read_bytes()==b'0\n' and not (p/'ORACLE.stderr').read_bytes()
for k,v in want.items():
    if k!='bounds':
        assert len(v['units'])==64 and v['sensitivity']['qualified'] and v['sensitivity']['swap_index']==0
mode=sys.argv[1]
assert mode in ('ordinary','checked-rust')
assert len(sys.argv)==2 if mode=='ordinary' else len(sys.argv)==5
b=p.parent/'xsh-release34d13701-shared'
if mode=='ordinary':
    for tool,h in [('xsh','97807843b025a8194718a85f7beb5da2a6678261fa739e20995b1ab5bb6d4ad8'),('xsht','2ef6ee8fd31b3134ad2c1e617271bf8cdc4830fca0226b665c8cca8d289e1fd9')]:
        assert sha((b/tool).read_bytes())==h
else:
    # Explicitly pinned legitimate compiler required; no alternate lookup/install.
    rustc=Path(sys.argv[2])
    assert rustc.is_absolute() and rustc.is_file() and sha(rustc.read_bytes())==sys.argv[3]
    expected_version_sha=sys.argv[4]
    assert re.fullmatch('[0-9a-f]{64}',expected_version_sha)
e=p/('semantic-'+mode+'-evidence');e.mkdir()
home=e/'home';tmp=e/'tmp';home.mkdir();tmp.mkdir()
env0={'PATH':'/usr/bin:/bin','HOME':str(home),'TMPDIR':str(tmp),'LC_ALL':'C.UTF-8','XSH_PREPARED_CACHE':'off'}
deadline=time.monotonic()+180
def caps():
    resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE,(1024**2,1024**2))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def child(stem,argv,route='default',limit=15,cohort=None):
    mem=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
    assert mem>=1536*1024 and shutil.disk_usage(p).free>=64*1024**2
    now=time.monotonic()
    seconds=min(limit,deadline-now,cohort-now if cohort is not None else limit)
    assert seconds>0,(stem,'budget exhausted')
    args=list(map(str,argv));env=env0.copy()
    if route=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    rec=dict(argv=args,env=env,status='started',timeout_s=seconds,AS=1024**3,FSIZE=1024**2)
    receipt=e/(stem+'.json');receipt.write_text(json.dumps(rec,indent=2)+'\n')
    with (e/(stem+'.stdout')).open('xb') as out,(e/(stem+'.stderr')).open('xb') as err:
        try:
            rc=subprocess.run(args,env=env,cwd=p,stdout=out,stderr=err,timeout=seconds,preexec_fn=caps).returncode
        except subprocess.TimeoutExpired:rc='timeout'
    out=(e/(stem+'.stdout')).read_bytes();err=(e/(stem+'.stderr')).read_bytes()
    rec.update(status=rc,stdout_sha256=sha(out),stderr_sha256=sha(err))
    receipt.write_text(json.dumps(rec,indent=2)+'\n')
    print(stem,rc,sha(out),sha(err),flush=True)
    return rc,out,err
def exact(stem,argv,route,text,cohort=None):
    actual=child(stem,argv,route,cohort=cohort)
    assert actual==(0,text.encode(),b''),(stem,actual)
if mode=='ordinary':
    for tool in ('xsh','xsht'):
        rc,out,err=child(tool+'-version',[b/tool,'--version'],limit=5)
        assert rc==0 and b'34d13701b43f9850420efc98e68b0f87bec74565' in out and not err
    for route in ('default','forced'):
        rc,out,err=child(route+'.check',[b/'xsht','check','--format','json',p/'semantic.xsh'],route,limit=5)
        assert rc==0 and not out and re.fullmatch(rb'xsht check: 1 file in [^\n]+\n',err),(route,rc,out,err)
    routes=['default','forced'];prefix=[b/'xsh',p/'semantic.xsh','--']
else:
    rc,out,err=child('rustc-version',[rustc,'--version','--verbose'],limit=5)
    assert rc==0 and sha(out)==expected_version_sha and not err
    bin=e/'checked-parity'
    rc,out,err=child('checked-rust-build',[rustc,'-O','-C','overflow-checks=yes',p/'semantic.rs','-o',bin],limit=30)
    assert rc==0 and not out and not err and bin.is_file()
    (e/'checked-parity.sha256').write_text(sha(bin.read_bytes())+'\n')
    routes=['checked'];prefix=[bin]
for route in routes:
    for k in ('search','adler','wordmix','listsum','elfread','merge'):
        cohort=time.monotonic()+15
        v=want[k]
        exact(f'{route}.{k}.units',prefix+['units',k],route,''.join(f'{j}\t{x}\n' for j,x in enumerate(v['units'])),cohort)
        for n in (1,2,64,65):
            count,fold=v['folds'][str(n)]
            exact(f'{route}.{k}.fold{n}',prefix+['fold',k,str(n),'17','37'],route,f'{count}\t{fold}\n',cohort)
        count,fold=v['sensitivity']['wrong_start']
        exact(f'{route}.{k}.wrong-start',prefix+['fold',k,'65','18','37'],route,f'{count}\t{fold}\n',cohort)
    bo=want['bounds']
    keys=['u64_at_0','u64_at_1']+(['xsh_u64_at_negative'] if mode=='ordinary' else [])+['locate_negative','locate_upper','merge_duplicate','wordmix_zero_count']
    expected=''.join(f'{k}\t{bo[k]}\n' for k in keys)+''.join(f'{k}_zero_count\t0\n' for k in ('search','adler','listsum','elfread','merge'))
    exact(route+'.bounds',prefix+['bounds'],route,expected)
    rc,out,err=child(route+'.invalid-schedule',prefix+['fold','search','1','17','2'],route,limit=5)
    assert rc==3 and not out and b'invalid semantic schedule' in err,(route,rc,out,err)
print('PASS exact functional cohort; no timing/native claim',flush=True)
