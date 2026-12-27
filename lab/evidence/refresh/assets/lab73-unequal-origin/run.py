import hashlib,json,os,shutil,signal,subprocess,sys,tarfile,time,stat
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
ROOT=Path(sys.argv[1]).resolve();TOOLS=Path(sys.argv[2]).resolve();ARCH=Path(sys.argv[3]).resolve()
assert sha((TOOLS/'xsh').read_bytes())=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
assert sha((TOOLS/'xsht').read_bytes())=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
assert sha(ARCH.read_bytes())=='bdde57014a1eab1e9d38f08740df59dc3d599c02ac51bdebb758b02c27a09fe0'
ROOT.mkdir(mode=0o700,parents=True,exist_ok=False);(ROOT/'tmp').mkdir(mode=0o700)
start=time.monotonic()
NAMES={'A':'A','B':'B-unequal-origin-abcdefghijklmnopqrstuv'}
folders={case:{k:ROOT/case/name for k,name in NAMES.items()} for case in ('fixture','lookup','xts')}
REPORT={'root_leaf_lengths':{k:len(v.encode()) for k,v in NAMES.items()},'source':{},'runs':[],'artifacts':[]}
def save():(ROOT/'execution.json').write_text(json.dumps(REPORT,indent=2)+'\n')
def write(root,rel,content):
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(content.encode() if isinstance(content,str) else content);return p
lit=str(folders['fixture']['A']/'helper.xsh')+'.Failure'
HELPER=('##! Schema fixture.\n## Error.\nexport error Failure = Bad(detail: Str)\n'
        '## Nominal package.\nexport nominal type Package = {id: Str}\n'
        '## Settings.\nexport type Settings = {literal: Str = '+json.dumps(lit)+', number: Int = 7}\n'
        '## Make settings.\nexport pure make() -> Settings { Settings() }\n'
        '## Make package.\nexport pure package() -> Package { Package(id: "ok") }\n'
        '## Physical module origin.\nexport pure own() -> Path? { module.path() }\n')
ENTRY=('use helper\nlet settings = helper.make()\nlet pkg = helper.package()\n'
       'let failure: helper.Failure = helper.Failure.Bad(detail: "failed")\n'
       'print $settings.literal\nprint $pkg.id\nprint $failure.message\nprint '+json.dumps(lit)+'\n'
       'let here = module.path() ?? p"/missing-origin"\n'
       'let owner = helper.own() ?? p"/missing-origin"\n'
       'print (here.display())\nprint (owner.display())\n')
LOOKUP='use choice\nprint choice.value()\n'
CHOICE=lambda n:'##! Choice.\n## Selected value.\nexport pure value() -> Int { '+str(n)+' }\n'
for k,t in folders['fixture'].items():
    write(t,'entry.xsh',ENTRY);write(t,'helper.xsh',HELPER)
for k,t in folders['lookup'].items():
    write(t,'entry.xsh',LOOKUP);write(t,'search/choice.xsh',CHOICE(11));write(t,'other/choice.xsh',CHOICE(33))
REPORT['source']['fixture']={'entry_sha':sha(ENTRY.encode()),'helper_sha':sha(HELPER.encode()),'literal_sha':sha(lit.encode()),'literal_len':len(lit.encode()),'root_lengths':{k:len(str(t).encode()) for k,t in folders['fixture'].items()}}
REPORT['source']['lookup']={'entry_sha':sha(LOOKUP.encode()),'sources':{str(n):sha(CHOICE(n).encode()) for n in (11,22,33)}}
save()
def run(case,k,label,step,script,cache,root_env='.',tool='xsh'):
    if time.monotonic()-start>350:raise ValueError('campaign timeout')
    if shutil.disk_usage(ROOT).free<200*1024**2:raise ValueError('disk guard')
    base=folders[case][k]
    rec=ROOT/'receipts'/(case+'-'+k+'-'+label+'-'+step+'.json');rec.parent.mkdir(mode=0o700,exist_ok=True)
    env={key:v for key,v in os.environ.items() if not key.startswith('XSH_')}
    env.update(XSH_MODULE_PATH=root_env,XSH_PREPARED_CACHE=str(cache),XSH_PREPARED_CACHE_VERIFY='1',XSH_PREPARED_CACHE_RECEIPT=str(rec),TMPDIR=str(ROOT/'tmp'))
    argv=[str(TOOLS/tool)]
    if tool=='xsht':argv+=['check']
    argv+=[str(base/script)]
    p=subprocess.Popen(argv,cwd=base,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    try:out,err=p.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid,signal.SIGKILL);p.communicate();raise
    receipt=[json.loads(x) for x in rec.read_text().splitlines()] if rec.exists() else []
    # Keep actual raw oracle private, public receipt normalized only for source path visibility.
    labelpath=ROOT/'raw'/case/k/(label+'-'+step)
    labelpath.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    labelpath.with_suffix('.out').write_bytes(out);labelpath.with_suffix('.err').write_bytes(err)
    row={'case':case,'arm':k,'label':label,'step':step,'tool':tool,'status':p.returncode,'stdout_sha':sha(out),'stderr_sha':sha(err),
         'stdout':out.replace(str(ROOT).encode(),b'<scratch>').decode('utf8','replace'),'stderr':err.replace(str(ROOT).encode(),b'<scratch>').decode('utf8','replace'),'receipt':receipt}
    REPORT['runs'].append(row);save()
    for r in receipt:
        if r['entry']['proof']=='trusted':raise ValueError('trusted proof forbidden')
    print(case,k,label,step,p.returncode,[r['entry'] for r in receipt],flush=True)
    return (p.returncode,out,err),receipt
def check(case,k,script):
    x,_=run(case,k,'check','off',script,'off',tool='xsht')
    if x[0]!=0:raise ValueError('source check')
    return x
def newcache(case):
    p=ROOT/'cache'/case;p.mkdir(mode=0o700,parents=True,exist_ok=False);return p
def snapshot(case,k,label,cache,before):
    d=ROOT/'artifacts'/case/k/label;d.mkdir(mode=0o700,parents=True,exist_ok=False)
    images=set(cache.glob('*.whole.xshprep'))-before[0]
    manifests=set(cache.glob('*.manifest.xshprep'))-before[1]
    row={'case':case,'arm':k,'label':label,'images':[],'manifests':[]}
    for group,paths in [('images',images),('manifests',manifests)]:
        for p in sorted(paths):
            b=p.read_bytes();target=d/(group+'-'+str(len(row[group]))+'.xshprep')
            target.write_bytes(b);target.chmod(0o400);assert sha(target.read_bytes())==sha(b)
            row[group].append({'file':target.name,'sha':sha(b),'bytes':len(b)})
    REPORT['artifacts'].append(row);save()
    return row
def full_hit(receipts):
    return any(r['entry']['lookup'] in ('hit','hit_checked') and r['phases']['full']['count']>=1 and r['entry']['proof']!='trusted' for r in receipts)
def parity(case,k,label,script,cache,expect=None,status=0,root_env='.',snap=False,require_fresh=False,require_hit=False):
    before=(set(cache.glob('*.whole.xshprep')),set(cache.glob('*.manifest.xshprep')))
    ref,_=run(case,k,label,'off',script,'off',root_env)
    if ref[0]!=status or (expect is not None and ref!=(status,expect,b'')):raise ValueError('reference oracle mismatch')
    got,rc=run(case,k,label,'enabled',script,cache,root_env)
    if got!=ref:raise ValueError('enabled mismatch')
    if require_fresh and not any(r['entry']['lookup']=='miss' and r['entry']['store']=='stored' for r in rc):raise ValueError('fresh cache miss/store absent')
    if snap:
        row=snapshot(case,k,label,cache,before)
        if require_fresh and (len(row['images'])!=1 or len(row['manifests'])!=1):raise ValueError('original artifact pair absent')
    repeat,rc2=run(case,k,label,'repeat',script,cache,root_env)
    if repeat!=ref:raise ValueError('repeat mismatch')
    if require_hit and not full_hit(rc2):raise ValueError('fresh same-origin Full cache hit absent')
    return ref
cache=newcache('fixture')
for k,t in folders['fixture'].items():
    check('fixture',k,'entry.xsh')
    expected=('\n'.join([lit,'ok','Failure.Bad',lit,str(t/'entry.xsh'),str(t/'helper.xsh')])+'\n').encode()
    parity('fixture',k,'original','entry.xsh',cache,expected,snap=True,require_fresh=True,require_hit=True)
    path=t/'helper.xsh';b=path.read_bytes();st=path.stat();path.write_bytes(b+b'\xff');os.utime(path,ns=(st.st_atime_ns,st.st_mtime_ns))
    try:
        err=parity('fixture',k,'invalid-utf8','entry.xsh',cache,status=2)
        if str(path).encode() not in err[2]:raise ValueError('diagnostic origin not actual helper')
    finally:path.write_bytes(b);os.utime(path,ns=(st.st_atime_ns,st.st_mtime_ns))
    parity('fixture',k,'restored','entry.xsh',cache,expected)
cache=newcache('lookup')
for k,t in folders['lookup'].items():
    local=t/'choice.xsh'
    parity('lookup',k,'initial-negative','entry.xsh',cache,b'11\n',root_env='search',snap=True,require_fresh=True,require_hit=True)
    local.write_text(CHOICE(22))
    parity('lookup',k,'local-shadow','entry.xsh',cache,b'22\n',root_env='search')
    local.unlink()
    parity('lookup',k,'negative-restored','entry.xsh',cache,b'11\n',root_env='search')
    local.symlink_to('other/choice.xsh')
    parity('lookup',k,'symlink-other','entry.xsh',cache,b'33\n',root_env='search',snap=True)
    local.unlink();local.symlink_to('search/choice.xsh')
    parity('lookup',k,'symlink-retarget','entry.xsh',cache,b'11\n',root_env='search',snap=True)
    local.unlink()
    parity('lookup',k,'symlink-removed','entry.xsh',cache,b'11\n',root_env='search')
# Bounded real unmodified consumer, same archive, guarded disk and deadline.
if shutil.disk_usage(ROOT).free<200*1024**2 or time.monotonic()-start>230:raise ValueError('resource guard before XTS')
def extract(t):
    t.mkdir(mode=0o700,parents=True)
    with tarfile.open(ARCH) as ar:ar.extractall(t,filter='data')
    top=list(t.iterdir())
    if len(top)!=1 or not top[0].is_dir():raise ValueError('archive root')
    for item in list(top[0].iterdir()):item.rename(t/item.name)
    top[0].rmdir()
    if sha((t/'tests/scanner.xsh').read_bytes())!='d53c5ca2082de5367e6f1cdc0618dc3de3c74bad155d5c2e159915e2e755a3ae':raise ValueError('scanner pin')
    return {str(f.relative_to(t)):sha(f.read_bytes()) for f in sorted(t.rglob('*')) if f.is_file() and not f.is_symlink()}
trees={k:extract(t) for k,t in folders['xts'].items()}
if trees['A']!=trees['B']:raise ValueError('XTS sources mismatch')
REPORT['source']['xts']={'files':len(trees['A']),'manifest_sha':sha(json.dumps(trees['A'],sort_keys=True,separators=(',',':')).encode()),'script_sha':trees['A']['tests/scanner.xsh'],'root_lengths':{k:len(str(t).encode()) for k,t in folders['xts'].items()}};save()
cache=newcache('xts')
for k,t in folders['xts'].items():
    check('xts',k,'tests/scanner.xsh')
    parity('xts',k,'scanner','tests/scanner.xsh',cache,b'scanner tests passed\n',snap=True,require_fresh=True,require_hit=True)
    now={str(f.relative_to(t)):sha(f.read_bytes()) for f in sorted(t.rglob('*')) if f.is_file() and not f.is_symlink()}
    if now!=trees[k]:raise ValueError('unmodified XTS source gate')
REPORT['complete']=True;save()
print('complete',len(REPORT['runs']),flush=True)
