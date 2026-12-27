import base64,bisect,hashlib,json,sys,zlib
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
p=Path(sys.argv[1]);result=(p/'result.json').read_bytes()
assert sha(result)=='a194250eaef72e3b07def3f01039afcd87c817197d63ae42fc0e9451d62be020'
cases=json.loads(result)['cases'];out={}
def residual(case,arm,row):
    original=(p/(case+'-'+arm+'.capsule.zlib')).read_bytes()
    assert sha(original)==row['compressed_sha']
    cap=json.loads(zlib.decompress(original))
    assert cap['format']=='LAB80-ORIGINAL-CAPSULE/1' and cap['activation'] is False
    assert cap['original_size']==row['bytes'] and cap['original_sha']==row['sha']
    headers=[x for x in cap['segments'] if x['kind']=='header'];assert len(headers)==1
    offset=headers[0]['offset']+headers[0]['length'];end=cap['original_size']-32
    assert 0<offset<=end
    chunks=[];parts=[];logical=0;cursor=0
    for s in cap['segments']:
        assert s['offset']==cursor and s['length']>0
        cursor+=s['length']
        if s['kind']!='opaque':continue
        raw=base64.b64decode(s['data']['bytes'],validate=True);assert len(raw)==s['length']
        lo=max(offset,s['offset']);hi=min(end,s['offset']+s['length'])
        if hi<=lo:continue
        part=raw[lo-s['offset']:hi-s['offset']]
        chunks.append((logical,lo-offset,len(part)));logical+=len(part);parts.append(part)
    assert cursor==cap['original_size']
    b=b''.join(parts);assert len(b)==logical
    return b,chunks
def locate(chunks,i):
    j=bisect.bisect_right([v[0] for v in chunks],i)-1
    if j<0:raise ValueError('opaque logical offset')
    at,physical,length=chunks[j]
    if i-at>=length:raise ValueError('opaque length')
    return physical+i-at
for case,data in cases.items():
    a,ac=residual(case,'A',data['capsule_A']);b,bc=residual(case,'B',data['capsule_B'])
    same_lengths=[x[2] for x in ac]==[x[2] for x in bc]
    count=0;samples=[]
    for i,(left,right) in enumerate(zip(a,b)):
        if left!=right:
            count+=1
            if len(samples)<16:samples.append({'opaque_stream_offset':i,'A_body_offset':locate(ac,i),'B_body_offset':locate(bc,i),'A_byte':left,'B_byte':right})
    out[case]={'A_body_opaque_bytes':len(a),'B_body_opaque_bytes':len(b),'A_body_opaque_sha':sha(a),'B_body_opaque_sha':sha(b),
        'opaque_segment_length_vectors_equal':same_lengths,'A_segment_count':len(ac),'B_segment_count':len(bc),'equal':a==b,
        'differing_common_bytes':count,'unpaired_bytes':abs(len(a)-len(b)),'first_differences':samples}
    print(case,out[case],flush=True)
(p/'opaque-residual.json').write_text(json.dumps(out,indent=2)+'\n')
