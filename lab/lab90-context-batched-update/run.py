#!/usr/bin/env python3
import hashlib,json,os,pathlib,signal,subprocess,time,tarfile,io,shutil
P=pathlib.Path;W=P.cwd()/'lab90-context-update';R=W/'raw';R.mkdir()
ORIGINAL=P('/tmp/lab16-full-xts.PzmMFM/source')
PIN=P.cwd()/'singularity-b-qual/xts-bin';X=PIN/'xsh';T=PIN/'xsht'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(X.read_bytes())=='4c98d578490d755316c8922bc7d582004b96dd26af490d204b3b36361b0b016f'
assert sha(T.read_bytes())=='8083ce60ddf32bf51e7036a4b2a30a996f99e1eebede9d4e1d82bdfced582fa7'
def git(*args):return subprocess.check_output(['git','-C',str(ORIGINAL),*args])
assert git('rev-parse','HEAD').decode().strip()=='da7241273b4f8fc5f8f86f0f6dad70dd20646851'
assert not git('status','--porcelain')
paths=['src','tests','tools.toml','xsht-config.ini']
tree=git('ls-tree','-r','HEAD',*paths);assert sha(tree)=='caa438eeab9a53b2717f6b4f940b6bb4c29ffda748bdf6bac06f4f5c7ff6e00a'
(R/'original-tree.txt').write_bytes(tree)
archive=git('archive','HEAD',*paths)
A=W/'A';B=W/'B';A.mkdir();B.mkdir()
for root in [A,B]:
    with tarfile.open(fileobj=io.BytesIO(archive)) as t:
        for m in t:
            if not m.isfile():continue
            p=P(m.name);assert not p.is_absolute() and '..' not in p.parts
            dst=root/p;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(t.extractfile(m).read())
def manifest(root):return {str(p.relative_to(root)):sha(p.read_bytes()) for p in sorted(root.rglob('*')) if p.is_file() and p.parts[len(root.parts)] in ('src','tests','tools.toml','xsht-config.ini')}
original=manifest(A);assert manifest(B)==original
src='src/parser/parser.xsh'
assert original[src]=='7ccf24f70feaee5a87478e6767d8e55df1762d0c6da5fe343064919cbf7156bd'
assert original['src/scanner/scanner.xsh']=='ad0f0f7b231a3daed269429e6ccf865c51d1c6a35b7cbf72206be2490c9ad509'
before=(B/src).read_bytes()
changes=[
(b'    s.context.arrow_parameters = outer_arrow_parameters\n    s.context.async_context = body_async\n    s.context.yield_context = body_yield\n',b'    s.context = {...s.context, arrow_parameters: outer_arrow_parameters, async_context: body_async, yield_context: body_yield}\n'),
(b'  s.context.block_depth = outer_block\n  s.context.brace_lists = outer_braces\n  s.context.scopes = outer_scopes\n  s.context.function_scope = outer_function_scope\n',b'  s.context = {...s.context, block_depth: outer_block, brace_lists: outer_braces, scopes: outer_scopes, function_scope: outer_function_scope}\n')]
candidate=before
for old,new in changes:
    assert candidate.count(old)==1
    candidate=candidate.replace(old,new)
(B/src).write_bytes(candidate)
target={**original,src:sha(candidate)};assert manifest(B)==target
(R/'source-A.json').write_text(json.dumps(original,sort_keys=True)+'\n')
(R/'source-B.json').write_text(json.dumps(target,sort_keys=True)+'\n')
(R/'two-hunk.diff').write_bytes(subprocess.run(['diff','-u',str(A/src),str(B/src)],capture_output=True).stdout)
(A/'controls.xsh').write_bytes((W/'controls.xsh').read_bytes())
goldpath=P('/tmp/lab16-full-xts.PzmMFM/lab30/receipt/profile-transpile-0-A/summary.json')
assert sha(goldpath.read_bytes())=='1b730142ab7a3824783827e6992fb11abeee4621cece79cab40fdb7e017cab08'
gold=json.loads(goldpath.read_text())
golden_tests={'parser':'d6cf992e070ce4c7cffae608c201fb1b70f2885a7a07d68d05094841b9ec9ca1','forms':'c6c964f443dceab3655a9087e152c4877dc4efa4b988ddd676f18c3da5447acb','operators':'1d28a85f12cf992943b957b5e650c2346e047809a6a4bd87620aa6bce840e325'}
def memory():return int(next(x.split()[1] for x in P('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
def invoke(case,root,tool,args,forced=False):
    d=R/case;d.mkdir()
    for p in ['home','cache','tmp']:(d/p).mkdir()
    env={'PATH':str(PIN)+':/usr/bin:/bin','LANG':'C','HOME':str(d/'home'),'TMPDIR':str(d/'tmp'),'XDG_CACHE_HOME':str(d/'cache'),'XSH_MODULE_PATH':str(root),'XSH_PREPARED_CACHE':'off'}
    if forced: env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    command=[str(tool),*args];samples=[memory()];assert samples[0]>=1572864
    reason=None
    with (d/'stdout').open('wb') as out,(d/'stderr').open('wb') as err:
        p=subprocess.Popen(['nice','-n','10',*command],cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
        began=time.monotonic()
        while p.poll() is None:
            free=memory();samples.append(free)
            if free<1572864:reason='memory'
            if time.monotonic()-began>45:reason=reason or 'timeout'
            if reason:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:p.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                break
            time.sleep(.2)
        rc=p.wait();samples.append(memory())
    info={'status':rc,'guard':reason,'min_available_kib':min(samples),'argv':command,'root':str(root),'forced':forced}
    (d/'receipt.json').write_text(json.dumps(info,sort_keys=True)+'\n')
    assert not reason and samples[-1]>=1572864,info
    assert manifest(root)==(original if root==A else target)
    print(case,rc,flush=True)
    return d,info
witness=b'error-cleanup 41:23\ncleanup 41:23\nerror-cleanup 19:23\ncleanup 19:23\ncontext batch controls ok\n'
for f in [False,True]:
    d,info=invoke('typed-forced' if f else 'typed-normal',A,X,['controls.xsh'],f)
    assert info['status']==0 and (d/'stdout').read_bytes()==witness and not (d/'stderr').read_bytes(),((d/'stdout').read_text(),(d/'stderr').read_text())
for root in [A,B]:
    for test,g in golden_tests.items():
        d,info=invoke(f'test-{root.name}-{test}',root,X,[f'tests/{test}.xsh'])
        assert info['status']==0 and sha((d/'stdout').read_bytes())==g and not (d/'stderr').read_bytes(),((d/'stdout').read_text(),(d/'stderr').read_text())
cases={}
files=['src/constants.ts','src/index.ts','src/internal.ts','src/restoreAll.ts','src/spy.ts','src/spyOn.ts','src/utils.ts']
def real(case,root,forced=False,stats=False):
    destination=root/'scratch-output';assert not destination.exists()
    argv=['src/xts.xsh','--','transpile','tests/external/tinyspy','scratch-output',*files]
    report=R/case/'stats.json'
    if stats:argv=['runtime-stats','--json',str(report),*argv]
    d,info=invoke(case,root,T if stats else X,argv,forced)
    assert info['status']==0 and sha((d/'stdout').read_bytes())==gold['stdout'] and not (d/'stderr').read_bytes()
    outputs={str(p.relative_to(destination)):sha(p.read_bytes()) for p in sorted(destination.rglob('*')) if p.is_file()}
    assert outputs==gold['outputs'],outputs
    shutil.rmtree(destination)
    row={'receipt':info,'outputs':outputs,'stdout_sha':sha((d/'stdout').read_bytes())}
    if stats:
        st=json.loads(report.read_text());assert st['tracking_active'] is True and st['status']==0 and st['stderr_bytes']==0
        row.update({'construction':st['construction'],'execution':st['execution'],'stats_sha':sha(report.read_bytes())})
    cases[case]=row
    (R/'real-summary.json').write_text(json.dumps(cases,sort_keys=True)+'\n')
    if stats:print(case,row['execution'],flush=True)
for root in [A,B]:real(f'forced-{root.name}',root,True,False)
for i,root in enumerate([A,B,B,A]):real(f'stats-{i}-{root.name}',root,False,True)
assert manifest(A)==original and manifest(B)==target
(R/'gate-status').write_text('typed both routes, 6 real tests, 2 forced CLI, 4 default stats all passed\n')
