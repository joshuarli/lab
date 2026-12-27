import copy, hashlib, itertools, json, os, pathlib, shutil, stat, struct, subprocess, sys, time
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve(); XSH=Path(sys.argv[2]).resolve(); OLD=Path(sys.argv[3]).resolve()
assert hashlib.sha256(XSH.read_bytes()).hexdigest()=="67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d"
ROOT.mkdir(mode=0o700,parents=True,exist_ok=False); start=time.monotonic()
def sha(b):return hashlib.sha256(b).hexdigest()
def hfile(p):return sha(p.read_bytes())
def report(name,value): (ROOT/(name+".json")).write_text(json.dumps(value,indent=2)+"\n")
rows=[]
def cache(name):
    p=ROOT/'cache'/name;p.mkdir(parents=True,mode=0o700,exist_ok=False);return p
def write(root,relative,text):
    p=root/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(text.encode() if isinstance(text,str) else text);return p
def run(label,base,script,args=(),roots='',setting='off'):
    assert time.monotonic()-start<350,"campaign timeout"
    rec=ROOT/(label+'.receipt')
    env={k:v for k,v in os.environ.items() if not k.startswith('XSH_')};env.update(XSH_MODULE_PATH=roots,XSH_PREPARED_CACHE=str(setting),XSH_PREPARED_CACHE_RECEIPT=str(rec),TMPDIR=str(ROOT))
    r=subprocess.run([str(XSH),str(script),'--',*args],cwd=base,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
    receipt=[json.loads(x) for x in rec.read_text().splitlines()] if rec.exists() else []
    out=(r.returncode,r.stdout,r.stderr)
    normalized=lambda s:s.replace(str(ROOT).encode(),b'<scratch>')
    rows.append(dict(label=label,rc=r.returncode,stdout_sha=sha(r.stdout),stderr_sha=sha(r.stderr),stdout_normalized=normalized(r.stdout).decode('utf8','replace'),stderr_normalized=normalized(r.stderr).decode('utf8','replace'),receipts=receipt))
    report('runtime',rows);print(label,r.returncode,[(x.get('entry'),x.get('units')) for x in receipt],flush=True)
    return out
def same(label,base,script,args=(),roots='',setting='off',expect=None,status=0):
    ref=run(label+'-off',base,script,args,roots,'off')
    assert ref[0]==status,(label,ref)
    if expect is not None: assert ref==(status,expect,b''),(label,ref,expect)
    for name in ('enabled','repeat'):
        assert run(label+'-'+name,base,script,args,roots,setting)==ref,label
    return ref
# Existing actual artifact inventory. Read-only, bounded parser; no rewriting.
class Reader:
    def __init__(self,b):self.b=b;self.i=0
    def take(self,n):
        assert 0<=n<=len(self.b)-self.i
        x=self.b[self.i:self.i+n];self.i+=n;return x
    def n(self,sz):return int.from_bytes(self.take(sz),'little')
    def raw(self,sz=4):return self.take(self.n(sz))
    def text(self):return self.raw().decode('utf8')
def envelope(p,tag):
    b=p.read_bytes();assert len(b)<64*1024*1024
    r=Reader(b);assert r.take(8)==b'XSHPREP1';identity=r.raw(8);key=r.take(32);assert r.raw(8).decode()==tag;payload=r.raw(8);seal=r.take(32);assert r.i==len(b)
    return b,payload,identity,key
def parse_image(p):
    b,body,identifier,key=envelope(p,'whole')
    r=Reader(body);assert r.take(8)==b'XSHIMG08';count=r.n(4);assert count<10000
    s=[(r.text(),r.take(32).hex()) for _ in range(count)]
    table_count=r.n(4);assert table_count<500000
    table=[r.text() for _ in range(table_count)];assert table==sorted(set(table))
    return b,body,identifier,key,s,table,r.b[r.i:]
def parse_proof(p):
    b,body,identifier,key=envelope(p,'proof-whole')
    r=Reader(body);assert r.take(8)==b'XSHPRF01';assert r.n(4)==1;exe=r.raw();digest=r.take(32);count=r.n(4);assert count<500000
    table=[r.text() for _ in range(count)];assert table==sorted(set(table))
    return b,body,identifier,key,exe,digest,table,r.b[r.i:]
audit={}
for case in ('xts','xld'):
    directory=OLD/'cache'/(case+'-xsh-receipts')
    pairs={}
    for p in directory.glob('*.whole.xshprep'):
        image=parse_image(p)
        labels=[x[0] for x in image[4]]
        roots=[str(OLD/'source'/case/k) for k in ('A','B')]
        matching=[k for k,root in zip(('A','B'),roots) if any(root+'/' in n for n in labels)]
        assert len(matching)==1 and matching[0] not in pairs
        proof=parse_proof(p.with_name(p.name.replace('.whole.xshprep','.proof-whole.xshprep')))
        assert proof[2:4]==image[2:4]
        pairs[matching[0]]=(image,proof)
    assert set(pairs)=={'A','B'}
    (a,ap),(b,bp)=pairs['A'],pairs['B']
    normalize=lambda text,k:text.replace(str(OLD/'source'/case/k),'<checkout>')
    src=[[(normalize(n,k),d) for n,d in x[4]] for k,x in [('A',a),('B',b)]]
    sym=[ [normalize(n,k) for n in x[5]] for k,x in [('A',a),('B',b)] ]
    prsym=[[normalize(n,k) for n in x[6]] for k,x in [('A',ap),('B',bp)]]
    def suffix_stats(x,y):
        return {'equal':x==y,'len_A':len(x),'len_B':len(y),'sha_A':sha(x),'sha_B':sha(y),'same_position_diff_bytes':sum(i!=j for i,j in zip(x,y))+abs(len(x)-len(y))}
    audit[case]={
        'image_file_sha':[sha(a[0]),sha(b[0])],'payload_sha':[sha(a[1]),sha(b[1])],'executable_identity_equal':a[2]==b[2],
        'source_count':[len(a[4]),len(b[4])],'source_names_different_positions':sum(x[0]!=y[0] for x,y in zip(a[4],b[4])),
        'normalized_source_vector_equal':src[0]==src[1],'source_digest_order_equal':[x[1] for x in a[4]]==[x[1] for x in b[4]],
        'symbols_count':[len(a[5]),len(b[5])],'symbol_table_equal':a[5]==b[5],'normalized_symbol_table_equal':sym[0]==sym[1],
        'root_containing_symbol_count':[sum(str(OLD/'source'/case/k) in n for n in x[5]) for k,x in [('A',a),('B',b)]],
        'symbol_pair_diffs_normalized':[(normalize(x,'A'),normalize(y,'B')) for x,y in zip(a[5],b[5]) if x!=y][:30],
        'body_after_source_and_symbols':suffix_stats(a[6],b[6]),'body_prefix_occurrences':[x[6].count(str(OLD/'source'/case/k).encode()) for k,x in [('A',a),('B',b)]],
        'proof_file_sha':[sha(ap[0]),sha(bp[0])],'proof_exe_equal':ap[4]==bp[4],'proof_stored_image_digest_different':ap[5]!=bp[5],
        'proof_symbol_count':[len(ap[6]),len(bp[6])],'proof_symbols_equal':ap[6]==bp[6],'proof_normalized_symbols_equal':prsym[0]==prsym[1],
        'proof_body_after_binding_and_symbols':suffix_stats(ap[7],bp[7])}
    def offsets(body,prefix):
        out=[]; pos=0
        while (at:=body.find(prefix,pos))!=-1:out.append(at);pos=at+len(prefix)
        return out
    ra,rb=[str(OLD/'source'/case/k).encode() for k in ('A','B')]
    oa,ob=offsets(a[6],ra),offsets(b[6],rb)
    expected=set(o+i for o in oa for i,(x,y) in enumerate(zip(ra,rb)) if x!=y)
    actual=set(i for i,(x,y) in enumerate(zip(a[6],b[6])) if x!=y)
    details={}
    for k,img,root,offs in [('A',a,ra,oa),('B',b,rb,ob)]:
        srcnames=set(n for n,_ in img[4]);classes={'known_source_name':0,'known_source_name_suffix':0,'other_string':0,'not_valid_length_prefixed_utf8':0}
        examples=[];spellings={}
        for o in offs:
            try:
                assert o>=4
                size=int.from_bytes(img[6][o-4:o],'little')
                assert len(root)<=size<=4096 and o+size<=len(img[6])
                name=img[6][o:o+size].decode()
                assert name.startswith(root.decode()) and all(ch.isprintable() for ch in name)
                n=normalize(name,k)
                if name in srcnames:classes['known_source_name']+=1;kind='known_source_name'
                elif any(name.startswith(v+'.') for v in srcnames):classes['known_source_name_suffix']+=1;kind='known_source_name_suffix'
                else:classes['other_string']+=1;kind='other_string'
                spellings[n]=spellings.get(n,0)+1
                if kind!='known_source_name' and len(examples)<10:examples.append(n)
            except (AssertionError,UnicodeError):classes['not_valid_length_prefixed_utf8']+=1
        details[k]={'counts':classes,'other_examples':examples,'normalized_spelling_counts':spellings}
    audit[case]['supplementary']={'identical_prefix_offsets':oa==ob,'only_expected_prefix_bytes_differ':expected==actual and len(a[6])==len(b[6]) and len(ra)==len(rb),'occurrence_count':len(oa),'actual_diff_positions':len(actual),'classified':details}
report('wire-audit',audit)
# Real published runtime fixture. All XSH source text under each A/B tree byte-identical at initial setup.
TREES={k:ROOT/'trees'/k for k in ('A','B')}
LEAF=lambda factor:f"##! Arithmetic.\n## Scale a value.\nexport pure scale(x: Int) -> Int {{ x * {factor} }}\n"
PLUGIN="##! Plugin.\nuse arith\n## Value.\nexport pure value(x: Int) -> Int { arith.scale(x) + 1 }\n"
LOADER="""type Plugin = module { export pure value(x: Int) -> Int }
let here = module.path() ?? p"/missing-origin"
for name in args {
  let plugin = module.load(fp"{here.parent()}/{name}.xsh")?.require(Plugin)?
  print plugin.value(5)
}
"""
NESTED="""##! Nested.
## Physical source.
export pure own() -> Path? { module.path() }
"""
HELPER="""##! Resource source.
use nested
## Physical source.
export pure own() -> Path? { module.path() }
## Nested source.
export pure nested_path() -> Path? { nested.own() }
## Current sibling data.
export proc data() -> Result[Str, Error] {
  let path = module.path() ?? p"/missing-origin"
  fp"{path.parent()}/asset.txt".read_text()
}
## Original entry operand.
export proc entry() { process.script_path()?.display() }
"""
PATH_MAIN="""use helper
use alias as alias_probe
type Origin = module {
  export pure own() -> Path?
  export pure nested_path() -> Path?
  export proc data() -> Result[Str, Error]
}
let lib = Path(args[0])
let loaded = module.load(fp"{lib}/alias.xsh")?.require(Origin)?
let p0 = module.path() ?? p"/missing-origin"
let p1 = helper.own() ?? p"/missing-origin"
let p2 = alias_probe.own() ?? p"/missing-origin"
let p3 = loaded.own() ?? p"/missing-origin"
let p4 = loaded.nested_path() ?? p"/missing-origin"
print (p0.display())
print helper.entry()?
print (p1.display())
print (p2.display())
print (p3.display())
print (p4.display())
print loaded.data()?
print "literal:/worktree/A/src/f.xsh"
"""
MAIN="use shared\nprint shared.value()\n"
SHARED=lambda n:f"##! Shared.\n## Value.\nexport pure value() -> Int {{ {n} }}\n"
for k,t in TREES.items():
    for f,src in [('arith.xsh',LEAF(2)),('first.xsh',PLUGIN),('second.xsh',PLUGIN),('loader.xsh',LOADER),('path-main.xsh',PATH_MAIN),('lib/helper.xsh',HELPER),('lib/nested.xsh',NESTED),('other/helper.xsh',HELPER),('other/nested.xsh',NESTED),('lib/asset.txt','asset-'+k),('other/asset.txt','other-'+k),('root-main.xsh',MAIN),('first-root/shared.xsh',SHARED(11)),('second-root/shared.xsh',SHARED(22))]:write(t,f,src)
    (t/'lib'/'alias.xsh').symlink_to('helper.xsh');(t/'path-alias').symlink_to('path-main.xsh')
c=cache('units')
for k,t in TREES.items():
    same(k+'-forward',t,'loader.xsh',['first','second'],'',c,b'11\n11\n')
    same(k+'-reverse',t,'loader.xsh',['second','first'],'',c,b'11\n11\n')
    # Existing unit admission must actually have stored or hit at least once, not infer from output.
for k,t in TREES.items():
    p=t/'arith.xsh';st=p.stat();p.write_text(LEAF(3));os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
    same(k+'-edited-leaf',t,'loader.xsh',['first','second'],'',c,b'16\n16\n')
    p.write_text(LEAF(2));os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
    same(k+'-restore-leaf',t,'loader.xsh',['first','second'],'',c,b'11\n11\n')
pc=cache('paths')
def path_expected(t,entry,chosen,asset):
    return ('\n'.join([str(t/'path-main.xsh'),str(entry),str(t/'lib/helper.xsh'),str(t/chosen/'helper.xsh'),str(t/chosen/'helper.xsh'),str(t/chosen/'nested.xsh'),asset,'literal:/worktree/A/src/f.xsh'])+'\n').encode()
for k,t in TREES.items():
    lib=[str(t/'lib')]
    for label,entry in [('relative','path-main.xsh'),('absolute',t/'path-main.xsh'),('alias','./path-alias')]:
        same(k+'-path-'+label,t,entry,lib,'lib',pc,path_expected(t,entry,'lib','asset-'+k))
    link=t/'lib'/'alias.xsh';link.unlink();link.symlink_to('../other/helper.xsh')
    same(k+'-alias-retarget',t,'path-main.xsh',lib,'lib',pc,path_expected(t,'path-main.xsh','other','other-'+k))
    link.unlink();link.symlink_to('helper.xsh')
    bad=t/'lib'/'helper.xsh';orig=bad.read_bytes();st=bad.stat();bad.write_bytes(orig+b'\xff');os.utime(bad,ns=(st.st_atime_ns,st.st_mtime_ns))
    try:
        r=same(k+'-invalid-import',t,'path-main.xsh',lib,'lib',pc,status=2)
        assert str(bad).encode() in r[2],(k,'diagnostic source')
    finally:bad.write_bytes(orig);os.utime(bad,ns=(st.st_atime_ns,st.st_mtime_ns))
    same(k+'-path-restore',t,'path-main.xsh',lib,'lib',pc,path_expected(t,'path-main.xsh','lib','asset-'+k))
rc=cache('roots')
for k,t in TREES.items():
    same(k+'-root-order',t,'root-main.xsh',[],'first-root:second-root',rc,b'11\n')
    same(k+'-root-reverse',t,'root-main.xsh',[],'second-root:first-root',rc,b'22\n')
    local=write(t,'shared.xsh',SHARED(33))
    same(k+'-root-shadow',t,'root-main.xsh',[],'first-root:second-root',rc,b'33\n')
    local.unlink()
    same(k+'-root-restore',t,'root-main.xsh',[],'first-root:second-root',rc,b'11\n')
    local.symlink_to('second-root/shared.xsh')
    same(k+'-root-symlink',t,'root-main.xsh',[],'first-root:second-root',rc,b'22\n')
    local.unlink();local.symlink_to('first-root/shared.xsh')
    same(k+'-root-retarget',t,'root-main.xsh',[],'first-root:second-root',rc,b'11\n')
    local.unlink()
    p=t/'first-root/shared.xsh';original=p.read_bytes();st=p.stat();p.write_bytes(SHARED(44).encode());os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
    same(k+'-root-samemtime',t,'root-main.xsh',[],'first-root:second-root',rc,b'44\n')
    p.write_bytes(original);os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
# Actual stale outer proof envelope. Dedicated own scratch cache, no resealing.
sc=cache('stale');A=TREES['A'];B=TREES['B']
for k,t in [('A',A),('B',B)]:
    before=set(sc.glob('*.proof-whole.xshprep'))
    same(k+'-proof-seed',t,'root-main.xsh',[],'first-root:second-root',sc,b'11\n')
    delta=set(sc.glob('*.proof-whole.xshprep'))-before
    assert len(delta)==1,(k,len(delta))
    if k=='A':pa=next(iter(delta))
    else:pb=next(iter(delta))
old=pb.read_bytes();foreign=pa.read_bytes();assert old!=foreign
pb.write_bytes(foreign);pb.chmod(0o600)
control=run('B-stale-proof',B,'root-main.xsh',[],'first-root:second-root',sc)
assert control==(0,b'11\n',b'')
assert run('B-restored-proof',B,'root-main.xsh',[],'first-root:second-root',sc)==control
assert pb.read_bytes()!=foreign
report('stale-proof',{'foreign_sha':sha(foreign),'original_B_sha':sha(old),'after_sha':hfile(pb),'replaced':True})
# Finite admission model, distinct from actual runtime. Conservative, path-relative graph.
# Exact source bytes, ordered roots/probes, slot identity, typed roles. Old proof always refused.
baseline={'version':1,'exe':'exact','roots':['near','first','second'],'sources':{'main.xsh':'entry','first/lib.xsh':'leaf'},
          'probes':[('near/lib.xsh','missing'),('first/lib.xsh','winner')],'slots':['main.xsh','first/lib.xsh'],
          'symlink':False,'ambiguous':False,'outside':False,'proof':None,'artifact_digest':sha(b'normalized-unit-body-v1'),'role':'source-slot','mtime':0}
FIELDS=['mtime','bytes','root-order','new-shadow','missing-winner','duplicate-slot','symlink','outside-root','wrong-exe','old-proof','wrong-artifact','unknown-role']
def mutate(mask):
    x=copy.deepcopy(baseline)
    for i,f in enumerate(FIELDS):
        if not (mask>>i)&1:continue
        if f=='mtime':x['mtime']=1
        elif f=='bytes':x['sources']['first/lib.xsh']='edited'
        elif f=='root-order':x['roots'].reverse()
        elif f=='new-shadow':x['probes'][0]=('near/lib.xsh','winner')
        elif f=='missing-winner':x['probes'][1]=('first/lib.xsh','missing')
        elif f=='duplicate-slot':x['slots'][1]=x['slots'][0]
        elif f=='symlink':x['symlink']=True
        elif f=='outside-root':x['outside']=True
        elif f=='wrong-exe':x['exe']='foreign'
        elif f=='old-proof':x['proof']='producer-A'
        elif f=='wrong-artifact':x['artifact_digest']=sha(b'stale-unit-body')
        elif f=='unknown-role':x['role']='untyped-name'
    return x
def admission(x):
    # independently specified concrete normalized contract checks.
    if x['version']!=1 or x['exe']!='exact' or x['proof'] is not None or x['artifact_digest']!=sha(b'normalized-unit-body-v1'):return False
    if x['symlink'] or x['ambiguous'] or x['outside'] or x['role']!='source-slot':return False
    if x['roots']!=['near','first','second'] or x['probes']!=[('near/lib.xsh','missing'),('first/lib.xsh','winner')]:return False
    if len(x['slots'])!=len(set(x['slots'])) or x['slots']!=['main.xsh','first/lib.xsh']:return False
    return set(x['sources'])==set(x['slots']) and [sha(x['sources'][p].encode()) for p in x['slots']]==[sha(b'entry'),sha(b'leaf')]
accepted=0
for mask in range(1<<len(FIELDS)):
    observed=admission(mutate(mask));expected=mask in (0,1)
    assert observed==expected,(mask,observed,expected)
    accepted+=observed
assert accepted==2
extras={}
for name,changes in [('wrong-version',{'version':2}),('ambiguous-identity',{'ambiguous':True}),('missing-slot',{'slots':['main.xsh']}),('unknown-source',{'sources':{'main.xsh':'entry','first/lib.xsh':'leaf','extra':'source'}}),('foreign-proof',{'proof':{'image':'other','context':'A'}})]:
    x=copy.deepcopy(baseline);x.update(changes);extras[name]=admission(x);assert not extras[name]
# Demonstrate explicit typed roles; opaque literal never interpreted as path.
def relocate(source,root):
    if source['slot']!='first/lib.xsh' or not (0<=source['offset']<=16) or source['definition'] != 0:return None
    return {'span':root+'/'+source['slot']+':'+str(source['offset']),
            'literal':source['literal'],'definition':(source['slot'],source['definition'])}
source={'slot':'first/lib.xsh','offset':7,'definition':0,'literal':'/worktree/A/src/f.xsh'}
a=relocate(source,'/worktree/A');b=relocate(source,'/worktree/B')
assert a['span']!=b['span'] and a['literal']==b['literal'] and a['definition']==b['definition']
for field,value in [('slot','other'),('offset',17),('offset',-1),('definition',1)]:
    wrong=dict(source);wrong[field]=value;assert relocate(wrong,'/worktree/B') is None
report('model',{'states':1<<len(FIELDS),'accepted':accepted,'refused':(1<<len(FIELDS))-accepted,'mismatches':0,'fields':FIELDS,'additional_refusals':extras,'typed_relocation_refusals':4,'relocation_A':a,'relocation_B':b})
print('DONE',len(rows),flush=True)
