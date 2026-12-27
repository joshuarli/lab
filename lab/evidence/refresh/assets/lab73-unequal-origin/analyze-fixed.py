import hashlib,json,collections,struct,sys,os,time
from pathlib import Path,PurePosixPath
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def frozen(p,h):
    s=Path(p).read_text()
    if sha(s.encode())!=h:raise ValueError('frozen decoder identity')
    return s
p48=frozen(sys.argv[1],'a501098940a93c4fb1362602839dda84b36bcaedf5001c00c1c51d6541a6abf9')
p57=frozen(sys.argv[2],'06436975e4ea23427a50704c42c015b77cbc48cea3e8d970da6be3214a51655d')
p64=frozen(sys.argv[3],'e5f5ca857ba344486afd50d156ca2132a997f0b2670b30568403e2f83210001b')
p65=frozen(sys.argv[4],'94f98edd7d56fbd6f0224ce418e89644bfa7e1d03ca031ec95c0a5cc1c563517')
ROOT=Path(sys.argv[5]).resolve();out=Path(sys.argv[6]).resolve()
exe=json.loads((ROOT/'execution.json').read_text());assert sha((ROOT/'execution.json').read_bytes())=='7610df80f6ffbfb2e0864b941f765f176e675cce2a3b62a9e520ba7b4e2047bb'
assert exe['complete'] and len(exe['runs'])==64
# Reuse exact frozen decoders in separate namespaces; no invocation of old
# experiment entrypoints/import-time runtime setup. Diagnostics stored locally.
diagnostics={}
ns48=dict(globals(),begin=time.monotonic(),NONE=(2**32)-1,save=lambda key,value:diagnostics.update({key:value}))
exec(p48[p48.index('class Reader:'):p48.index('# Exact typed variable-middle decoder.')],ns48)
exec(p48[p48.index('def E(*variants):'):p48.index('# Independent pure controls.')],ns48)
def prior57():
    ns=dict(globals())
    text=p57[p57.index('def sha('):p57.index('# Independent synthetic typed controls; raw integer same word must not count.')].replace('Path(sys.argv[1]).read_text()','p48')
    exec(text,ns)
    return ns
ns57=prior57()
ns64=prior57();exec(p48[p48.index('def word('):p48.index('def offsets(')],ns64)
exec(p64[p64.index('TYPE_TAGS='):p64.index('def refuse(f):')],ns64)
ns65=prior57()
exec(p48[p48.index('def word('):p48.index('def validate_refs(')],ns65)
exec(p48[p48.index('def error_payload('):p48.index('def classify_middle(')],ns65)
exec(p65[p65.index('MANIFEST='):p65.index('def refuse(f):')],ns65)
assert ns57['FIRST']==ns64['FIRST']==ns65['FIRST']==2099
NAMES={'A':'A','B':'B-unequal-origin-abcdefghijklmnopqrstuv'}
def clean(s):return str(s).replace(str(ROOT),'<scratch>')
def inspect_blob(a,group):
    row=a[group][0];d=ROOT/'artifacts'/a['case']/a['arm']/a['label']/row['file'];b=d.read_bytes()
    if len(b)!=row['bytes'] or sha(b)!=row['sha']:raise ValueError('original snapshot identity')
    return b
def arm_info(a):
    c,k,label=a['case'],a['arm'],a['label'];root=str(ROOT/c/NAMES[k]);known=[str(ROOT/c/NAMES[x]) for x in NAMES] if c=='fixture' else [root]
    blob=inspect_blob(a,'images')
    src,symbols,body=ns48['headers'](blob)
    row={'case':c,'arm':k,'label':label,'image_sha':sha(blob),'image_bytes':len(blob),'body_bytes':len(body),'source_count':len(src),'symbol_count':len(symbols),
         'root_len':len(root.encode()),'root_symbol_count':sum(v.startswith(root+'/') for v in symbols),'manifest_count':len(a['manifests']),
         'actual_root_occurrences':sum(len(ns48['offsets'](body,r.encode())) for r in known),'activation':False}
    if len(a['manifests'])!=1:
        row['decision']='held original manifest snapshot absent after same-key overwrite'
        # Exact image headers may still corroborate positive lexical path and
        # canonical Name suffix, but do not infer manifest bytes.
        row['header_sources']=[clean(n) for n,_ in src]
        row['root_names']=[clean(n) for n in symbols if n.startswith(root+'/')]
        return row
    manifest=inspect_blob(a,'manifests');row['manifest_sha']=sha(manifest)
    ie,_,_,_=ns65['env'](blob,'whole');me,_,mp,_=ns65['env'](manifest,'manifest')
    if ie!=me:raise ValueError('snapshot executable identity')
    try:
        m=ns65['manifest'](mp,root,src)
        row['manifest_rows']=dict(collections.Counter(r[0] for r in m['rows']))
    except Exception as e:
        row['decision']='held manifest origin/alias';row['error']=clean(e);return row
    # LAB48 independently locates actual typed source/symbol path rows and
    # semantic sections by fresh source-defined shape, not reused offsets.
    diagnostics.clear()
    try:
        middle=ns48['classify_middle'](blob,[x.encode() for x in known])
        row['middle_role_counts']=middle['role_counts']
        row['middle_end']=middle['middle_end']
        row['pool_start']=middle['pool_start']
        if middle['role_counts'].get('outside_unclassified',0) or middle['role_counts'].get('pool_untyped',0):
            row['decision']='held unclassified typed path role'
            row['unknown_records']=[x for x in middle['records'] if x['role']=='outside_unclassified' or x['role']=='string_pool' and not x.get('prior_refs') and not x.get('error_refs')]
            return row
    except Exception as e:
        row['decision']='held independent middle decoder';row['error']=clean(e)
        return row
    try:
        names=ns57['scan'](blob,middle,known)
        sem=ns64['scan'](blob,middle,known)
        row['name_role_counts']=names['roles'];row['semantic_role_counts']=sem['roles'];row['semantic_end']=sem['body_end']
        plan=ns65['build'](blob,middle,names,sem,root,known,mp)
        row['decision']='qualified bounded canonical plan, activation held';row['plan']=plan
    except Exception as e:
        row['decision']='held independent Name/semantic/plan decoder';row['error']=clean(e)
    return row
report={'pinned_execution_sha':sha((ROOT/'execution.json').read_bytes()),'arms':[],'pairs':{}}
for a in exe['artifacts']:
    if not a['images']:
        continue
    row=arm_info(a);report['arms'].append(row)
    print(a['case'],a['arm'],a['label'],row['decision'],row.get('error',''),row.get('plan',{}).get('plan_sha',''),flush=True)
    out.write_text(json.dumps(report,indent=2)+'\n')
for c,label in [('fixture','original'),('lookup','initial-negative'),('xts','scanner')]:
    a,b=[next(r for r in report['arms'] if r['case']==c and r['arm']==k and r['label']==label) for k in ('A','B')]
    combined={'root_len_delta':b['root_len']-a['root_len'],'body_size_delta':b['body_bytes']-a['body_bytes'],
              'both_plan_decoded':'plan' in a and 'plan' in b,'decisions':[a['decision'],b['decision']]}
    if combined['both_plan_decoded']:
        x,y=a['plan'],b['plan']
        combined.update(plan_equal=x['plan']==y['plan'],plan_sha=[x['plan_sha'],y['plan_sha']],
                        residual_equal=x['body_residual_hash']==y['body_residual_hash'],
                        partition_counts=[collections.Counter(v['decision'] for v in z['pool_rows'].values()) for z in (x,y)],
                        logical_edges=[x['edges_count'],y['edges_count']])
        if not combined['plan_equal']:combined['decision']='held logical plan mismatch under new lengths'
        else:combined['decision']='exact canonical model equality; activation held'
    report['pairs'][c]=combined
    print('PAIR',c,combined,flush=True)
    out.write_text(json.dumps(report,indent=2)+'\n')
