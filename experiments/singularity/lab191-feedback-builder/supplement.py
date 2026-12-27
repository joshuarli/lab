"""Four supplemental source-contract rows; no edits to the original manifest."""
import ast
import hashlib
import json
import pathlib
import re
import sys
import zlib

root=pathlib.Path('.')
donor=(root/'tests/codec/inflate_test.xsh').read_text()
stored=ast.literal_eval(re.search(r'^const STORED = (b"[^"\n]*")$', donor,re.M).group(1))
plain=bytes(range(256))*256
compressor=zlib.compressobj(6,zlib.DEFLATED,zlib.MAX_WBITS,8,zlib.Z_FIXED)
encoded=compressor.compress(plain)+compressor.flush()
assert len(plain)==65536 and zlib.decompress(encoded)==plain
rows=[
 ('trailing',stored+b'\0',12,'a compressed section has trailing bytes',None),
 ('negative-valid',stored,-1,'a compressed section is truncated',None),
 ('negative-bad-header',bytes(7),-1,'a compressed section is truncated',None),
 ('exact-cap',encoded,len(plain),None,plain),
]
manifest=[]
for name,data,size,problem,expected in rows:
    expected_line=(name+'|malformed|'+name+'|'+name+': malformed: '+problem
                   if problem else name+'|ok|'+expected.hex())
    manifest.append(dict(name=name,size=size,bytes=len(data),
        input_hex=data.hex(),input_sha256=hashlib.sha256(data).hexdigest(),
        expected_data_sha256=hashlib.sha256(expected).hexdigest() if expected is not None else None,
        expected_line=expected_line))
(root/'supplement-manifest.json').write_text(json.dumps({'python':sys.version,'zlib':zlib.ZLIB_VERSION,'rows':manifest},indent=2)+'\n')
for module,filename in [('inflate','supplement-baseline.xsh'),('candidate','supplement-treatment.xsh')]:
    script=f'use src.codec.{module}\nuse src.contracts.failure\n'
    script+=f'''proc observe(name: Str, data: Bytes, size: Int) {{
  match {module}.zlib(name,data,size) {{
    Ok(value) => print "${{name}}|ok|${{value.hex()}}"
    Err(failure.LinkError.Malformed {{input, message}}) => print "${{name}}|malformed|${{input}}|${{message}}"
    Err(failure.LinkError.Limit {{limit, message}}) => print "${{name}}|limit|${{limit}}|${{message}}"
    Err(_) => print "${{name}}|unexpected"
  }}
}}
'''
    for row in manifest:
        literal='b"'+''.join('\\x%02x'%b for b in bytes.fromhex(row['input_hex']))+'"'
        script+=f'observe("{row["name"]}", {literal}, {row["size"]})\n'
    (root/filename).write_text(script)
print('supplement 4 rows, Python exact-cap oracle, manifest',hashlib.sha256((root/'supplement-manifest.json').read_bytes()).hexdigest())
