from pathlib import Path
import tarfile,re,hashlib,struct,json
P=Path
W=P.cwd()/'lab122-static-table';F=W/'fixture';F.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
ARCH=P('singularity-b-qual/xts.tgz')
assert sha(ARCH.read_bytes())=='bdde57014a1eab1e9d38f08740df59dc3d599c02ac51bdebb758b02c27a09fe0'
with tarfile.open(ARCH,'r:gz') as t:
 src=t.extractfile('xts-296bb3346211fa91a6b28aeca644ea636430ac5c/src/scanner/unicode.xsh').read()
assert sha(src)=='037488f9053badc5ad6108669fa70ce695b477fec7faa957ec39404f74342cc9'
generated=P('singularity-b-qual/xts4201-src/.work/tmp/release-readiness/native-package/oracle/compiled.rs').read_bytes()
assert sha(generated)=='ba4a82fa242e6cd01f8e8c15bca645f660c057bbdee7afdcb02c1cd33a044ee2'
MAGIC=b'XSI64LE1'
MIN=-(1<<63);MAX=(1<<63)-1
def gate(vals,declared='List[Int]',literal=True,immutable=True):
 return declared=='List[Int]' and literal is True and immutable is True and type(vals) is list and len(vals)>=16 and all(type(x) is int and MIN<=x<=MAX for x in vals)
def encode(vals):
 if not gate(vals):raise ValueError('fallback')
 return MAGIC+struct.pack('<Q',len(vals))+b''.join(struct.pack('<q',v) for v in vals)
# Independent inverse: never struct.unpack; shape checked before result.
def decode(blob,expected):
 if sha(blob)!=expected:return 'digest',None
 if len(blob)<16:return 'size',None
 if blob[:8]!=MAGIC:return 'header',None
 n=int.from_bytes(blob[8:16],'little',signed=False)
 payload=len(blob)-16
 if payload%8:return 'shape',None
 if n<16 or n!=payload//8:return 'count',None
 vals=[int.from_bytes(blob[16+i*8:24+i*8],'little',signed=True) for i in range(n)]
 return 'ok',vals
def at(vals,i):
 return vals[i] if type(i) is int and 0<=i<len(vals) else None
man={'source_sha':sha(src),'compiled_sha':sha(generated),'tables':{},'controls':{}}
rows={}
source_module=[]
for name,i,n,lsha,esha in [('starts',0,1320,'fa643a32661ee3eea80b25ac207a7da92b9684288885a3a7cee90348e2205b6a','824277bc3f1cadcdfea5a73ad9f69e6c731ec82fcc363be4962b5359186113c2'),('parts',1,1538,'a5f26335d505c8c818d7f4ca07a450392f7cf15d50577eb09020b118aaec1fa3','1d0aa48b0f099983be634a2e072c460e7d2c58139f882b660a3d4f01ecce4caa')]:
 m=re.search(rb'^const '+name.encode()+rb' = (\[([\d,\s]+)\])',src,re.M)
 assert m and sha(m[1])==lsha
 vals=[int(x) for x in re.findall(rb'\d+',m[2])]
 g=re.search(rb'^            constant'+str(i).encode()+rb': (V::list\(vec!\[.+\]\)),\n',generated,re.M)
 assert g and sha(g[1])==esha
 chunks=g[1][len(b'V::list(vec!['):-2].split(b', ')
 vals2=[int(re.fullmatch(rb'V::int\((-?\d+)_i64\)',x)[1]) for x in chunks]
 assert len(vals)==n and vals==vals2
 blob=encode(vals);dig=sha(blob);actual=decode(blob,dig)
 assert actual==('ok',vals)
 assert [at(actual[1],i) for i in range(n)]==vals
 assert all(at(actual[1],i) is None for i in [-1,MIN,n,MAX])
 assert at(actual[1],0)==vals[0] and at(actual[1],n-1)==vals[-1]
 (F/(name+'.i64le')).write_bytes(blob)
 expr=f'V::from_static_i64_le(include_bytes!("{name}.i64le"), {n}, "{dig}")?'.encode()
 (F/(name+'.baseline-expression.txt')).write_bytes(g[1]+b'\n')
 (F/(name+'.candidate-expression.txt')).write_bytes(expr+b'\n')
 source_module.append(b'export const '+name.encode()+b': List[Int] = '+m[1]+b'\n')
 rows[name]=vals
 man['tables'][name]={'count':n,'source_literal_bytes':len(m[1]),'source_literal_sha':sha(m[1]),'baseline_expression_bytes':len(g[1]),'baseline_expression_sha':sha(g[1]),'candidate_expression_bytes':len(expr),'candidate_expression_sha':sha(expr),'payload_bytes':n*8,'sidecar_bytes':len(blob),'sidecar_sha':dig,'first':vals[0],'last':vals[-1],'min':min(vals),'max':max(vals),'runtime_matches_expected':True}
(F/'literal_data.xsh').write_bytes(b'\n'.join(source_module))
signed=[MIN,MAX,-1,0,1,-2,2,-128,127,-32768,32767,-4294967296,4294967296,-9223372036854775807,65536,-65536]
b=encode(signed); dig=sha(b); assert decode(b,dig)==('ok',signed)
(F/'signed.i64le').write_bytes(b);man['signed']={'values':signed,'sha':dig,'bytes':len(b)}
# Malformed exact bytes; recomputed hash isolates syntax errors except intended
# same-length tamper, which uses original expected hash.
good=(F/'starts.i64le').read_bytes()
bad={
 'short':(good[:12],None,'size'),
 'magic':(b'BADTABLE'+good[8:],None,'header'),
 'count':(good[:8]+struct.pack('<Q',1321)+good[16:],None,'count'),
 'highcount':(good[:8]+struct.pack('<Q',(1<<64)-1)+good[16:],None,'count'),
 'truncated':(good[:-1],None,'shape'),
 'trailing':(good+b'X',None,'shape'),
 'empty':(MAGIC+struct.pack('<Q',0),None,'count'),
 'short_valid_shape':(MAGIC+struct.pack('<Q',1)+struct.pack('<q',-1),None,'count'),
 'tamper':(good[:-1]+bytes([good[-1]^1]),sha(good),'digest'),
}
for name,(data,expected,err) in bad.items():
 expected=expected or sha(data)
 assert decode(data,expected)==(err,None)
 (F/(name+'.i64le')).write_bytes(data)
 man['controls'][name]={'bytes':len(data),'sha':sha(data),'expected_sha':expected,'error':err}
fallback={
 'empty':([],{}),'short':([1]*15,{}),'bool':([1]*15+[True],{}),'null':([1]*15+[None],{}),
 'mixed':([1]*15+['2'],{}),'overflow':([1]*15+[MAX+1],{}),'underflow':([1]*15+[MIN-1],{}),
 'optional_declared':([1]*16,{'declared':'List[Int?]'}),'any_declared':([1]*16,{'declared':'Any'}),
 'dynamic':([1]*16,{'literal':False}),'mutable':([1]*16,{'immutable':False}),
 'unknown':([1]*16,{'declared':None})}
for label,(vals,kwargs) in fallback.items():
 assert not gate(vals,**kwargs),label
assert gate(signed)
man['fallback_refused']=list(fallback)
man['expected_stdout_sha']=sha(b''.join(json.dumps(rows[n],separators=(',',':')).encode()+b'\n' for n in ['starts','parts']))
(F/'expected.stdout').write_bytes(b''.join(json.dumps(rows[n],separators=(',',':')).encode()+b'\n' for n in ['starts','parts']))
(F/'manifest.json').write_text(json.dumps(man,sort_keys=True,indent=2)+'\n')
print(json.dumps(man,sort_keys=True,indent=2))
