"""Generate one deterministic valid DEFLATE maximum-distance witness."""
import hashlib
import json
from pathlib import Path
import struct
import zlib

literal=bytes((i*73+(i>>8)*17)&255 for i in range(32768))
expected=literal+literal[:3]
bits=[]
def least(value,width):
    for bit in range(width):
        bits.append((value>>bit)&1)
def huffman(value,width):
    for bit in range(width-1,-1,-1):
        bits.append((value>>bit)&1)

# Fixed final block, length symbol 257 (length 3), distance symbol 29,
# extra field 8191 (24577 + 8191 = 32768), end-of-block 256.
least(1,1)
least(1,2)
huffman(1,7)
huffman(29,5)
least(8191,13)
huffman(0,7)
while len(bits)%8:
    bits.append(0)
tail=bytes(sum(bits[i+j]<<j for j in range(8)) for i in range(0,len(bits),8))
encoded=b'\x78\x01\x00'+struct.pack('<HH',len(literal),65535-len(literal))+literal+tail+struct.pack('>I',zlib.adler32(expected))
assert zlib.decompress(encoded)==expected
manifest={'input_sha256':hashlib.sha256(encoded).hexdigest(),'input_bytes':len(encoded),
          'decoded_sha256':hashlib.sha256(expected).hexdigest(),'decoded_bytes':len(expected),
          'literal_sha256':hashlib.sha256(literal).hexdigest(),'literal_bytes':len(literal),
          'zlib_version':zlib.ZLIB_VERSION,'fixed_tail_hex':tail.hex()}
Path('max-distance.bin').write_bytes(encoded)
Path('max-distance-expected.bin').write_bytes(expected)
Path('max-distance-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
literal_source='b"'+''.join('\\x%02x'%v for v in encoded)+'"'
for mod,arm in [('inflate','baseline'),('candidate','treatment')]:
    script=f'use src.codec.{mod}\nuse src.contracts.failure\n'
    script+=f'let data = {literal_source}\n'
    script+=f'''match {mod}.zlib("max-distance",data,32771) {{
  Ok(value) => print "ok|${{value.hex()}}"
  Err(failure.LinkError.Malformed {{input, message}}) => print "malformed|${{input}}|${{message}}"
  Err(_) => print "unexpected"
}}
'''
    Path(f'max-distance-{arm}.xsh').write_text(script)
print(json.dumps(manifest,separators=(',',':')))
