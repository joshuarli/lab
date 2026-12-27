#!/usr/bin/env python3
"""LAB69: graph-based invalidation model, not a checked-state cache."""
import copy, hashlib, json, os, pathlib, shutil, struct, subprocess
from collections import defaultdict, deque
P = pathlib.Path
ROOT = P.cwd()
WORK = ROOT/'lab69-invalidation'
RAW = WORK/'raw'
RAW.mkdir(exist_ok=False)
XSHT = ROOT/'singularity-mir-trancheA-cases-4201fdd5/release4201-bin/xsht'
PM = ROOT/'lab58-pm-scope.ZlSGoH/source'
XTS = ROOT/'singularity-b-qual/xts4201-src'
PROJ = {'pm': (WORK/'pm','pm.xsh'), 'xts': (WORK/'xts','src/xts.xsh')}
VERSION = '4201fdd5ccafb958839a81aa25558a671ed31d9c'
PRODUCT = '07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9'
def digest(x): return hashlib.sha256(x).hexdigest()
def enc(x): return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def dump(p,x): p.write_bytes(enc(x)+b'\n')
def filehash(p): return digest(p.read_bytes())
def guard():
    available = int(next(s.split()[1] for s in P('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))
    if available < 1572864: raise RuntimeError(f'memory guard: {available}')
    return available
assert filehash(XSHT)==PRODUCT
# Verify frozen PM file manifest (source rows; dynamic recipe fixture is outside study).
for row in (PM.parent/'raw/source-before.tsv').read_text().splitlines():
    name,sha,mode = row.split('\t')
    if name.startswith('source/'):
        p=PM.parent/name
        assert filehash(p)==sha and format(p.stat().st_mode & 0o777,'o')==mode, name
assert filehash(PM.parent/'raw/manifest-shapes.json')=='f88af96617cfe47d3a00d389a1d05b9d2f2f3daf8e4d01a64948cd3e34155475'
# Read exactly the source binary wire: successive length-prefixed UTF-8 name/text.
wire = XTS/'.work/tmp/release-readiness/native-package/cli/sources'
raw = wire.read_bytes()
assert digest(raw)=='9ce55dbd7e25f94ff816099b789d0061eed10d1c9517ac3dd31835757455a115'
assert filehash(wire.parent/'image')=='7c1d1452829e39691b8e843804129ddb441683fc10bfc48613555262a72ac592'
pos=0
def take():
    global pos
    if pos+8>len(raw): raise ValueError('truncated source length')
    n,=struct.unpack_from('<Q',raw,pos)
    pos += 8
    if n>len(raw)-pos: raise ValueError('truncated source bytes')
    out=raw[pos:pos+n]; pos+=n; out.decode('utf-8',errors='strict')
    return out
xts_expected={}; xts_embedded={}
while pos<len(raw):
    name,text=take().decode(),take()
    if name.startswith('<xsh-stdlib:'):
        assert name not in xts_embedded
        xts_embedded[name]=digest(text)
    else:
        p=P(name).relative_to(XTS)
        assert str(p) not in xts_expected and (XTS/p).read_bytes()==text
        xts_expected[str(p)]=digest(text)
# PM exact prior two projected command manifests have same closure.
rows=[x for x in json.loads((PM.parent/'raw/manifest-shapes.json').read_text()) if x['counts']['f']==33]
assert len(rows)==2 and rows[0]['rows']==rows[1]['rows']
pm_expected={x.removeprefix('<scratch>/source/') for x in rows[0]['files']}
assert len(pm_expected)==33
pm_expected.add('pm.xsh')
stdlib = {k:[r[1] for r in rows[0]['rows'] if r[0]=='s'] for k in ('pm',)}
stdlib['xts']=sorted(xts_embedded)
dump(RAW/'provenance.json', {'product':PRODUCT,'revision':VERSION,'pm_user_paths':sorted(pm_expected),'pm_embedded_labels':stdlib['pm'],'xts_user_sources':xts_expected,'xts_embedded_sources':xts_embedded})
for src,dst in [(PM,PROJ['pm'][0]),(XTS/'src',PROJ['xts'][0]/'src')]:
    shutil.copytree(src,dst,ignore=shutil.ignore_patterns('.work','.git'))
def observe(root, node, target):
    # Match root search, ordered distinct candidate paths, remove self.
    name=target['name']
    rel=P(*name.split('.')).with_suffix('.xsh')
    choices=list(dict.fromkeys([str((P(node).parent/rel)),str(rel)]))
    choices=[c for c in choices if c!=node]
    observations=[]
    classification=target['resolution']
    if classification=='standard':
        return {'name':name,'kind':'standard','global_epoch':True,'probes':[]}
    for c in choices:
        p=root/c
        if not p.exists():
            assert not p.is_symlink(), ('dangling/unmodeled symlink',c)
            observations.append([c,'missing'])
            continue
        assert p.is_file()
        canonical=str(p.resolve(strict=True).relative_to(root.resolve(strict=True)))
        observations.append([c,'found',canonical,filehash(p),'symlink' if p.is_symlink() else 'regular',os.readlink(p) if p.is_symlink() else None])
        if classification=='file':
            assert c==target['path'], (node,target,choices,observations)
            break
    if classification=='file':
        assert observations[-1][1]=='found'
        return {'name':name,'kind':'file','path':target['path'],'probes':observations}
    if classification=='library':
        # Existing exact source copies would require actual embedded byte comparison.
        assert all(o[1]=='missing' for o in observations), ('embedded source copy unmodeled',node,target)
        return {'name':name,'kind':'library','library':target['library'],'probes':observations}
    raise ValueError(target)
def graph(project, case, expected=0):
    root,entry=PROJ[project]
    before=guard()
    p=subprocess.run([str(XSHT),'module-graph','--root',str(root),'--entry',entry],capture_output=True,timeout=30,env={'PATH':'/usr/bin:/bin','LANG':'C','XSH_PREPARED_CACHE':'off'})
    after=guard()
    prefix=RAW/f'{project}-{case}'
    P(str(prefix)+'.stdout').write_bytes(p.stdout)
    P(str(prefix)+'.stderr').write_bytes(p.stderr)
    dump(P(str(prefix)+'.receipt'),{'rc':p.returncode,'mem_before_kib':before,'mem_after_kib':after})
    assert p.returncode==expected,(project,case,p.returncode,p.stderr.decode(errors='replace'))
    if expected:
        assert not p.stdout and p.stderr
        return None
    assert not p.stderr
    g=json.loads(p.stdout)
    assert g['entries']==[entry]
    nodes={}
    for n in g['modules']:
        node=n['path']; path=root/node
        assert node not in nodes and path.is_file()
        canonical=str(path.resolve(strict=True).relative_to(root.resolve(strict=True)))
        records=[observe(root,node,t) for t in n['imports']]
        edges=[x['path'] for x in records if x['kind']=='file']
        nodes[node]={'source_sha':filehash(path),'named_path':node,'canonical':canonical,
                     'link':os.readlink(path) if path.is_symlink() else None,
                     'imports':records,'edges':edges}
    assert all(d in nodes for n in nodes.values() for d in n['edges'])
    return {'epoch':{'compiler':PRODUCT,'stdlib':'embedded-in:'+PRODUCT,'schema':1,
                     'roots':['importer','fixed-project-root'],'scope':'checked-unit-model-not-image'},
            'nodes':nodes}
def full(g):
    """Independent reference: recursively collect all exact rows from each root."""
    out={}
    for start in g['nodes']:
        seen=set()
        def walk(n):
            if n in seen: return
            seen.add(n)
            for d in g['nodes'][n]['edges']: walk(d)
        walk(start)
        out[start]=digest(enc([g['epoch'],[(p,g['nodes'][p]) for p in sorted(seen)]]))
    return out
def candidate(g,old,old_keys):
    """Reverse old/new dependency union, dirty SCC co-invalidation by reachability."""
    dirty={n for n in set(old['nodes'])|set(g['nodes']) if old['nodes'].get(n)!=g['nodes'].get(n)}
    if old['epoch']!=g['epoch']: dirty.update(old['nodes']);dirty.update(g['nodes'])
    initial=set(dirty)
    reverse=defaultdict(set)
    for v in [old,g]:
        for n,r in v['nodes'].items():
            for d in r['edges']: reverse[d].add(n)
    queue=deque(dirty)
    while queue:
        n=queue.popleft()
        for d in reverse[n]-dirty:
            dirty.add(d);queue.append(d)
    # Independently collect row closure with fixed-point sets for dirty units,
    # rather than the reference recursive walk.
    closures={n:{n} for n in g['nodes']}
    changing=True
    while changing:
        changing=False
        for n,r in g['nodes'].items():
            new=closures[n].union(*(closures[d] for d in r['edges']))
            if len(new)!=len(closures[n]): closures[n]=new;changing=True
    out={n:old_keys[n] for n in g['nodes'] if n not in dirty}
    for n in dirty & set(g['nodes']):
        out[n]=digest(enc([g['epoch'],[(p,g['nodes'][p]) for p in sorted(closures[n])]]))
    return out,initial,dirty
report=[]
def compare(project,case,old,new,expect_change=True,mutant=None):
    oldkeys=full(old); newkeys=full(new); result,initial,dirty=candidate(new,old,oldkeys)
    changed={n for n in set(oldkeys)|set(newkeys) if oldkeys.get(n)!=newkeys.get(n)}
    assert result==newkeys,(project,case,'stale')
    assert changed<=dirty and bool(changed)==expect_change,(project,case,'expected change')
    # An explicit counterexample: stale keys while pretending selected inputs didn't change.
    if mutant:
        wrong=mutant(copy.deepcopy(new),old)
        stale,_,_=candidate(wrong,old,oldkeys)
        # Against full new state, only shared nodes where identity would incorrectly be retained.
        stale_retained=sorted(n for n in changed & set(oldkeys) & set(newkeys) if stale.get(n)==oldkeys[n])
        assert stale_retained,(project,case,'mutant not falsified')
    else: stale_retained=[]
    row={'project':project,'case':case,'old_units':len(oldkeys),'new_units':len(newkeys),
         'initial_dirty':sorted(initial),'invalidated':sorted(dirty),'changed':sorted(changed),
         'reused':sorted(set(newkeys)-dirty),'counterexample_stale':stale_retained}
    report.append(row)
    dump(RAW/'comparisons.json',report)
def replace(p, before, after):
    raw=p.read_bytes(); assert raw.count(before)==1,(p,before)
    p.write_bytes(raw.replace(before,after))
    return raw
def edit_case(project,case,path,before,after):
    root,_=PROJ[project]
    p=root/path
    orig=replace(p,before,after)
    try:
        new=graph(project,case)
        def ignore_source(g,old):
            g['nodes'][path]['source_sha']=old['nodes'][path]['source_sha']
            # Direct importer observations of digest must also be ignored in the weaker mutant.
            for node in g['nodes']:
                for imp in g['nodes'][node]['imports']:
                    for a in imp['probes']:
                        if a[1]=='found' and a[2]==path: a[3]=old['nodes'][path]['source_sha']
            return g
        compare(project,case,base[project],new,mutant=ignore_source)
    finally: p.write_bytes(orig)
base={p:graph(p,'base') for p in PROJ}
assert set(base['pm']['nodes'])==pm_expected,(set(base['pm']['nodes'])-pm_expected,pm_expected-set(base['pm']['nodes']))
assert set(base['xts']['nodes'])==set(xts_expected),(set(base['xts']['nodes'])-set(xts_expected),set(xts_expected)-set(base['xts']['nodes']))
dump(RAW/'baseline-model.json',base)
for p in PROJ: compare(p,'no-op-other-command',base[p],base[p],False)
edit_case('pm','export-name','pm/digest.xsh',b'digest_is_sha256(',b'digest_is_sha257(')
edit_case('pm','effect-clause','pm/digest.xsh',b'[error] -> Result[Str, Error]',b'[error, fs] -> Result[Str, Error]')
edit_case('pm','lexical-alias','pm/fingerprint.xsh',b'use pm.digest as pm_digest',b'use pm.digest as pm_other_digest')
edit_case('xts','type-only','src/core/model.xsh',b'export type Span = {start: Int, end: Int}',b'export type Span = {start: Int, end: Str}')
pmroot,_=PROJ['pm']; src=pmroot/'pm/digest.xsh'; shadow=pmroot/'pm/pm/digest.xsh'
assert not shadow.exists();shadow.parent.mkdir()
try:
    for variant in ['shadow-copy','shadow-alias']:
        if variant=='shadow-copy': shutil.copyfile(src,shadow)
        else: shadow.symlink_to('../digest.xsh')
        try:
            g=graph('pm',variant)
            # A cache observing only old winners would incorrectly retain all keys.
            compare('pm',variant,base['pm'],g,mutant=lambda new,old:copy.deepcopy(old))
        finally: shadow.unlink()
finally: shadow.parent.rmdir()
backup=src.read_bytes();src.unlink()
try:
    assert graph('pm','missing-winner',expected=2) is None
finally: src.write_bytes(backup)
for p in PROJ:
    restored=graph(p,'restored')
    compare(p,'exact-restore',base[p],restored,False)
    for component in ['compiler','stdlib']:
        g=copy.deepcopy(base[p]);g['epoch'][component]+=':different'
        compare(p,component+'-epoch',base[p],g,mutant=lambda g,o:{**g,'epoch':o['epoch']})
# Actual XTS-derived graph model only: introduce opposite edges between real adjacent
# units to stress cycle creation/split and effect change; not an XSH import claim.
a='src/scanner/scanner.xsh'; b='src/core/model.xsh'
assert b in base['xts']['nodes'][a]['edges']
g=copy.deepcopy(base['xts']);g['nodes'][b]['edges'].append(a)
g['nodes'][b]['synthetic_effect_summary']='pure'
compare('xts','model-scc-create',base['xts'],g)
h=copy.deepcopy(g);h['nodes'][b]['synthetic_effect_summary']='fs'
compare('xts','model-scc-effect',g,h,mutant=lambda new,old:copy.deepcopy(old))
compare('xts','model-scc-split',h,base['xts'])
# Unrelated file outside the graph is not a graph unit, but negative candidate creation was tested.
for p in PROJ:
    root,_=PROJ[p]; unrelated=root/'lab69-unrelated.xsh'; assert not unrelated.exists()
    unrelated.write_text('export const LAB69 = 1\n')
    try: compare(p,'unrelated-file',base[p],graph(p,'unrelated-file'),False)
    finally: unrelated.unlink()
dump(RAW/'result.json',{'cases':len(report),'all_match':True,'comparisons':report,'missing_winner_refused':True})
print(json.dumps([{'project':r['project'],'case':r['case'],'units':r['new_units'],'dirty':len(r['invalidated']),'reused':len(r['reused']),'stale_mutant':len(r['counterexample_stale'])} for r in report],indent=2))
