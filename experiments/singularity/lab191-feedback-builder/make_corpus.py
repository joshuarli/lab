import ast, hashlib, json, pathlib, re, sys, zlib
root=pathlib.Path(".")
src=(root/"tests/codec/inflate_test.xsh").read_text()
const={n:ast.literal_eval(v) for n,v in re.findall(r'^const (\w+) = (b?"[^"\n]*")$',src,re.M)}
rows=[]
def add(name,data,size,expected=None):
    if expected is not None:
        assert len(expected)==size and zlib.decompress(data)==expected
    rows.append(dict(name=name,input_hex=data.hex(),bytes=len(data),size=size,input_sha256=hashlib.sha256(data).hexdigest(),expected_hex=None if expected is None else expected.hex(),expected_sha256=None if expected is None else hashlib.sha256(expected).hexdigest()))
for suffix,size in [('ABBREV',166),('ARANGES',48),('INFO',196),('LINE',109),('STR',164)]:
    add('DWARF_'+suffix,const['LLVM_ZLIB_DEBUG_'+suffix],size,const['LLVM_PLAIN_DEBUG_'+suffix])
add('STORED',const['STORED'],12,b'hello stored')
add('FIXED',const['FIXED'],30,b'aaaaaaaaaabbbbbbbbbbaaaaaaaaaa')
add('DYNAMIC',const['DYNAMIC'],125,const['TEXT'].encode())
# Existing source-owned malformed controls from donor, not newly crafted inputs.
s,f,d=(const[x] for x in ('STORED','FIXED','DYNAMIC'))
add('size11',s,11); add('size13',s,13); add('invalid-distance',bytes.fromhex('780103020000000000'),3)
add('fixed-too-short',f,3);add('wrong-header',bytes(7),1);add('wrong-checksum',s[:19]+bytes(4),12);add('short-stored',s[:5],12)
for i in range(len(d)): add('trunc%02d'%i,d[:i],125)
for i in range(2,len(d)-4): add('flip%02d'%i,d[:i]+bytes([d[i]^1])+d[i+1:],125)
# Owned valid data only, with exact Python decompression.
for name,plain,level,strategy in [
    ('empty',b'',6,zlib.Z_DEFAULT_STRATEGY),('binary',bytes([0,255])*64,0,zlib.Z_DEFAULT_STRATEGY),
    ('overlap1',b'A'*1024,6,zlib.Z_FIXED),('overlap2',b'AB'*1024,6,zlib.Z_FIXED),
    ('larger_valid',bytes(range(256))*128,6,zlib.Z_DEFAULT_STRATEGY)]:
    c=zlib.compressobj(level,zlib.DEFLATED,zlib.MAX_WBITS,8,strategy)
    add(name,c.compress(plain)+c.flush(),len(plain),plain)
# Research cap is an intentional refusal, separate from equivalence comparisons.
add('cap-reject',s,65537)
# Freeze before running source.
(root/'manifest.json').write_text(json.dumps({'python':sys.version,'zlib':zlib.ZLIB_VERSION,'rows':rows},indent=2)+'\n')
for module,filename in [('inflate','baseline.xsh'),('candidate','treatment.xsh')]:
    content=f'use src.codec.{module}\nuse src.contracts.failure\n'
    content+=f'''proc observe(name: Str, data: Bytes, size: Int) {{
  match {module}.zlib(name,data,size) {{
    Ok(value) => print "${{name}}|ok|${{value.hex()}}"
    Err(failure.LinkError.Malformed {{input, message}}) => print "${{name}}|malformed|${{input}}|${{message}}"
    Err(failure.LinkError.Limit {{limit, message}}) => print "${{name}}|limit|${{limit}}|${{message}}"
    Err(_) => print "${{name}}|unexpected"
  }}
}}
'''
    for row in rows:
      literal='b"'+''.join('\\x%02x'%b for b in bytes.fromhex(row['input_hex']))+'"'
      content+=f'observe("{row["name"]}", {literal}, {row["size"]})\n'
    (root/filename).write_text(content)
print('rows',len(rows),'positive',sum(r['expected_hex'] is not None for r in rows),'manifest',hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest())
