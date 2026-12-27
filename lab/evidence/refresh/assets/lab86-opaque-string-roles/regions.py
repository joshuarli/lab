import hashlib,json,struct,sys,collections
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
p=Path(sys.argv[7]).read_text()
assert sha(p.encode())=='69123e47988fdba126d4b81c823c2e19e09dbfac11043b49c211295e69ff0378'
exec(p[:p.index("report={'pinned_execution_sha'")])
frozen=Path(sys.argv[8]).read_bytes()
assert sha(frozen)=='6423e4e5bac4a4a98c9a37a3785f703c2c870aaee5296645eb8a27b1a45f300b'
prior=json.loads(frozen)
residual=Path(sys.argv[9]).read_bytes()
assert sha(residual)=='72c0a0b134f1b858c68e57207512038f97554a6699c7d8607a3ccd74726d54bd'
diffs=json.loads(residual)['lab73-fixture']['first_differences']
ret={}
for arm in 'AB':
    a=next(x for x in exe['artifacts'] if (x['case'],x['arm'],x['label'])==('fixture',arm,'original'))
    old=next(x for x in prior['arms'] if (x['case'],x['arm'],x['label'])==('fixture',arm,'original'))
    blob=inspect_blob(a,'images');assert sha(blob)==old['image_sha']
    sources,syms,body=ns48['headers'](blob)
    e,prefix,_=ns48['prefix'](body,len(sources))
    middle,_,_,pool=ns48['middle'](body,e,old['pool_start'])
    _,strings,_,be=ns48['parse_pool'](body,pool,True)
    _,_,_,bb=ns48['parse_pool'](body,be,False)
    s=ns64['Suffix'](body,bb,len(sources),lambda *args:None)
    s.run();assert s.r.i==len(body)
    # Suffix's semantic anchor wraps children; use the nonoverlapping leaf map only.
    suffix={k:v for k,v in s.a.items() if k!='semantic'}
    rows={**prefix,**middle,**suffix,'string_pool':[pool,len(strings),be],'byte_pool':[be,0,bb]}
    offsets=[x[arm+'_body_offset'] for x in diffs]
    owners=[]
    extra=ns57['vectors'](body,prefix,'extra','I')
    blocks=ns57['vectors'](body,prefix,'blocks','4IB3s')
    for at in offsets:
        sec=[(k,v) for k,v in rows.items() if v[0]<=at<v[2]]
        if len(sec)!=1:raise ValueError('nonunique section')
        name,bounds=sec[0];record={'at':at,'section':name,'bounds':bounds}
        if name=='extra':
            if (at-prefix['extra'][0]-4)%4:raise ValueError('not aligned word')
            w=(at-prefix['extra'][0]-4)//4;record['word_index']=w;frames=[]
            for tags,data in [('tags','data'),('patterns','pattern_data'),('stages','stage_data'),('values','value_data')]:
                ts=ns57['vectors'](body,prefix,tags,'B');rs=ns57['vectors'](body,prefix,data,'II')
                assert len(ts)==len(rs)
                for i,((t,),(lo,n)) in enumerate(zip(ts,rs)):
                    if lo>len(extra) or n>len(extra)-lo:raise ValueError('frame bounds')
                    if lo<=w<lo+n:frames.append([tags,i,t,lo,n,w-lo])
            for i,row in enumerate(ns57['vectors'](body,prefix,'driver_steps','11IB3s')):
                lo,n=row[:2]
                if lo>len(extra) or n>len(extra)-lo:raise ValueError('driver bounds')
                if lo<=w<lo+n:frames.append(['driver_steps',i,row[11],lo,n,w-lo])
            for i,row in enumerate(blocks):
                lo,n=row[:2]
                if lo>len(extra) or n>len(extra)-lo:raise ValueError('block bounds')
                if lo<=w<lo+n:frames.append(['blocks',i,row[4],lo,n,w-lo])
            if not frames:raise ValueError('no declared frame')
            record['frames']=frames
        owners.append(record)
    ret[arm]={'image_sha':sha(blob),'body_size':len(body),'body_sha':sha(body),'prefix_end':e,'pool_start':pool,'byte_pool_end':bb,'suffix_end':s.r.i,'owners':owners}
dest=Path(sys.argv[6]);dest.write_text(json.dumps(ret,indent=2)+'\n')
print(json.dumps(ret,indent=2))
