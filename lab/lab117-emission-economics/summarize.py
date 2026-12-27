import pathlib,json,hashlib,gzip,base64,tarfile,re
P=pathlib.Path
w=P('lab117-emission-census'); raw=(w/'results.json').read_bytes();d=json.loads(raw)
def sha(x):return hashlib.sha256(x).hexdigest()
summary={}
for k,a in d['results'].items():
 r={key:v for key,v in a.items() if key not in ['functions','group','sources']}
 r['largest_functions']=sorted(a['functions'].values(),key=lambda v:-v['code_bytes'])[:6]
 r['largest_source_groups']=sorted(a['group'].items(),key=lambda v:-v[1]['code_bytes'])[:6]
 r['nonproject_sources']=[x for x in a['sources'] if x['origin']!='project-archive-exact']
 summary[k]=r
f=next(v for v in d['results']['xld-cli-balias']['functions'].values() if v['name'].endswith('/src/cli/table.xsh.table'))
with tarfile.open('singularity-b-qual/xld.tgz','r:gz') as t:
 b=t.extractfile('xld-a18d27b6dd885f487a7a7d65623753e9f6183bae/src/cli/table.xsh').read()
m=re.search(rb'^export pure table\(\) -> List\[Spec\] \{\n',b,re.M); assert m
n=re.search(rb'^}\n',b[m.end():],re.M);assert n
s=b[m.start():m.end()+n.end()]
(w/'summary.json').write_text(json.dumps({'schema':1,'results_file_sha256':sha(raw),'summaries':summary,'comparisons':d['comparisons'],'xld_cli_table_source_span':{'source_function_bytes':len(s),'source_sha256':sha(s),'generated':f}},sort_keys=True,indent=2)+'\n')
# Reversible full raw result archive in independently SHA-pinned chunks, no
# generated source/program payloads, only the text census result.
z=gzip.compress(raw,compresslevel=9,mtime=0)
encoded=base64.b64encode(z).decode()
parts=[]
for i,start in enumerate(range(0,len(encoded),64000)):
 name=f'results-{i:02d}.gzip.b64'
 part=encoded[start:start+64000].encode('ascii')+b'\n'
 (w/name).write_bytes(part)
 parts.append({'name':name,'bytes':len(part),'sha256':sha(part)})
(w/'results-manifest.json').write_text(json.dumps({'schema':1,'encoding':'ascii base64 chunks; strip terminal newline from each; concatenate; base64 decode; gzip decompress','raw_bytes':len(raw),'raw_sha256':sha(raw),'gzip_bytes':len(z),'gzip_sha256':sha(z),'parts':parts},sort_keys=True,indent=2)+'\n')
assert gzip.decompress(base64.b64decode(b''.join((w/part['name']).read_bytes().strip() for part in parts)))==raw
