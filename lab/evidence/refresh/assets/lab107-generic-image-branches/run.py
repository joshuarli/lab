# Owned complete source fixture campaign. Original prepared-product images only.
import hashlib,json,os,shutil,signal,subprocess,sys,time
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def req(ok,m):
    if not ok:raise ValueError(m)
ROOT=Path(sys.argv[1]).resolve();TOOLS=Path(sys.argv[2]).resolve()
req(sha((TOOLS/'xsh').read_bytes())=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d','published xsh')
req(sha((TOOLS/'xsht').read_bytes())=='07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9','published xsht')
names={'A':'A','B':'B-unequal-origin-abcdefghijklmnopqrstuv'}
literal=str(ROOT/'family'/names['A']/'first.xsh')+'.Choice'
family='''use first
use second
use provider
enum State: Str { Same = "same", Different = "different" }
pure selected(event) -> Bool { event.action == .Same }
pure unused(event) -> Bool { event.action == .Same }
pure forwarded(event) -> Bool { selected(event) }
pure guarded(event) -> Bool { if event != null { event.action == .Same } else { false } }
pure optional(flag: Bool) -> first.Choice? { if flag { first.Same } else { null } }
print (selected({action: optional(true)}))
print (selected({action: optional(false)}))
print (selected({action: first.Same}))
print (selected({action: first.FirstOther}))
print (forwarded({action: second.Same}))
print (forwarded({action: second.SecondOther}))
print (guarded({action: first.Same}))
print (provider.selected({action: first.Same}))
print (provider.selected({action: second.SecondOther}))
print (selected({action: Same}))
print (selected({action: Different}))
print '''+json.dumps(literal)+'\n'
fixtures={
'family':{'entry.xsh':family,
   'first.xsh':'##! First choices.\n## First choice.\nexport enum Choice { Same, FirstOther }\n',
   'second.xsh':'##! Second choices.\n## Second choice.\nexport enum Choice { Same, SecondOther }\n',
   'provider.xsh':'##! Generic choice selection.\nuse first\nuse second\n## Select matching choices.\nexport pure selected(event) -> Bool { event.action == .Same }\n'},
'override':{'entry.xsh':'''pure rebuild(row) { let _ = row.name; {...row, name: "changed", index: 7} }
pure other(row) { let _ = row.name; {...row, name: "other", index: 8} }
let unused = {foreign: true}
let result = rebuild({name: "old", extra: 9})
assert result.extra == 9
print $result.extra
print $result.name
print $result.index
'''},
'materialization':{'entry.xsh':'''pure first(value) { value }
pure second(value) { value }
let original = {copy: first, other: second, marker: true}
var held = original
assert held.copy(11) == 11
assert held.other("demo") == "demo"
assert held.marker
print (held.copy(11))
print (held.other("demo"))
print $held.marker
'''},
'union':{'entry.xsh':'use model\nlet value = model.same("s")\nassert value is Str\nprint "union-ok"\n',
         'model.xsh':'##! Union fixture.\ntype Row[T] = {value: Int}\n## Returns its argument.\nexport pure same(r: Union[Row[Int], Str]) -> Union[Row[Int], Str] { r }\n'},
'bad-family':{'entry.xsh':'enum A { Same, Other }\nenum B { Missing }\npure selected(event) -> Bool { event.action == .Same }\nassert selected({action: Missing})\n'},
'bad-materialization':{'entry.xsh':'pure first(value) { value }\nvar box = {apply: first}\nlet integer = box.apply(7)\nlet text = box.apply("demo")\n'},
}
expected={'family':('true\nfalse\ntrue\nfalse\ntrue\nfalse\ntrue\ntrue\nfalse\ntrue\nfalse\n'+literal+'\n').encode(),
          'override':b'9\nchanged\n7\n','materialization':b'11\ndemo\ntrue\n','union':b'union-ok\n'}
negative={'bad-family':'check.inferred-variant','bad-materialization':'check.type-mismatch'}
report={'source':{c:{f:sha(t.encode()) for f,t in files.items()} for c,files in fixtures.items()},
        'literal_sha':sha(literal.encode()),'literal_length':len(literal.encode()),'root_lengths':{c:{k:len(str(ROOT/c/v).encode()) for k,v in names.items()} for c in fixtures},
        'expected_stdout_sha':{c:sha(o) for c,o in expected.items()},'negative_classes':negative,'runs':[],'artifacts':[]}
# Source planning output is deterministic and does not create roots or execute product.
if len(sys.argv)>3 and sys.argv[3]=='--source-manifest':
    print(json.dumps({k:v for k,v in report.items() if k not in ('runs','artifacts')},indent=2));raise SystemExit(0)
ROOT.mkdir(mode=0o700,parents=True,exist_ok=False);(ROOT/'tmp').mkdir(mode=0o700)
start=time.monotonic()
def save():(ROOT/'execution.json').write_text(json.dumps(report,indent=2)+'\n')
def run(case,arm,label,cache,force=False,tool='xsh'):
    req(time.monotonic()-start<350 and shutil.disk_usage(ROOT).free>150*1024**2,'resource bound')
    base=ROOT/case/names[arm];receipt=ROOT/'receipts'/case/arm/(label+'.json')
    receipt.parent.mkdir(parents=True,exist_ok=True)
    env={k:v for k,v in os.environ.items() if not k.startswith('XSH_')}
    env.update(XSH_MODULE_PATH='.',XSH_PREPARED_CACHE=str(cache),XSH_PREPARED_CACHE_VERIFY='1',XSH_PREPARED_CACHE_RECEIPT=str(receipt),TMPDIR=str(ROOT/'tmp'))
    if force:env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
    argv=[str(TOOLS/tool)]+(['check'] if tool=='xsht' else [])+[str(base/'entry.xsh')]
    proc=subprocess.Popen(argv,cwd=base,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    try:stdout,stderr=proc.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid,signal.SIGKILL);proc.communicate();raise
    rc=[json.loads(x) for x in receipt.read_text().splitlines()] if receipt.exists() else []
    req(all(r['entry']['proof']!='trusted' for r in rc),'trusted proof forbidden')
    raw=ROOT/'raw'/case/arm;raw.mkdir(parents=True,exist_ok=True)
    (raw/(label+'.stdout')).write_bytes(stdout);(raw/(label+'.stderr')).write_bytes(stderr)
    entry={'case':case,'arm':arm,'label':label,'tool':tool,'force_frames':force,'status':proc.returncode,'stdout_sha':sha(stdout),'stderr_sha':sha(stderr),
       'stdout':stdout.replace(str(ROOT).encode(),b'<scratch>').decode('utf8','replace'),'stderr':stderr.replace(str(ROOT).encode(),b'<scratch>').decode('utf8','replace'),'receipts':rc}
    report['runs'].append(entry);save()
    print(case,arm,label,proc.returncode,[r.get('entry') for r in rc],flush=True)
    return (proc.returncode,stdout,stderr),rc
def snapshot(case,arm,cache):
    d=ROOT/'artifacts'/case/arm;d.mkdir(mode=0o700,parents=True,exist_ok=False)
    record={'case':case,'arm':arm,'images':[],'manifests':[]}
    for group,pattern in [('images','*.whole.xshprep'),('manifests','*.manifest.xshprep')]:
        for p in sorted(cache.glob(pattern)):
            b=p.read_bytes();q=d/(group+'-'+str(len(record[group]))+'.xshprep')
            q.write_bytes(b);q.chmod(0o400);req(sha(q.read_bytes())==sha(b),'snapshot')
            record[group].append({'file':q.name,'sha':sha(b),'bytes':len(b)})
    report['artifacts'].append(record);save();return record
for case,files in fixtures.items():
    for arm,leaf in names.items():
        base=ROOT/case/leaf;base.mkdir(mode=0o700,parents=True)
        for f,t in files.items():(base/f).write_bytes(t.encode())
        req(all(sha((base/f).read_bytes())==report['source'][case][f] for f in files),'source content')
        cache=ROOT/'cache'/case/arm;cache.mkdir(mode=0o700,parents=True)
        check,_=run(case,arm,'check','off',tool='xsht')
        ref,_=run(case,arm,'ordinary','off')
        force,_=run(case,arm,'forced','off',True)
        req(force==ref,'normal/forced mismatch '+case)
        if case in expected:
            req(check[0]==0 and ref==(0,expected[case],b''),'positive source/oracle mismatch '+case)
        else:
            req(check[0]!=0 and ref[0]==2 and negative[case].encode() in ref[2] and ref[1]==b'','negative oracle mismatch '+case)
        got,rc=run(case,arm,'cold',cache)
        req(got==ref,'cold mismatch '+case)
        snap=snapshot(case,arm,cache)
        hit,rc2=run(case,arm,'warm',cache)
        req(hit==ref,'warm mismatch '+case)
        stored=any(r['entry']['lookup']=='miss' and r['entry']['store']=='stored' for r in rc)
        fullhit=any(r['entry']['lookup'] in ('hit','hit_checked') and r['phases']['full']['count']>=1 for r in rc2)
        if case in negative:
            req(not snap['images'] and not stored,'negative admitted')
            snap['admission']='negative refused'
        elif stored:
            req(len(snap['images'])==len(snap['manifests'])==1 and fullhit,'fresh original Full image/hit gate')
            snap['admission']='stored original and verified Full hit'
        else:
            req(not snap['images'],'unexpected image absent store receipt')
            snap['admission']='held no prepared image, exact receipt retained'
        req(all(sha((base/f).read_bytes())==report['source'][case][f] for f in files),'source mutation')
        save()
report['complete']=True;save()
