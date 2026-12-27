"""Independent narrow parser of the selected valid bitstream and output oracle."""
import hashlib
import json
from pathlib import Path
import zlib

data=Path('max-distance.bin').read_bytes()
expected=Path('max-distance-expected.bin').read_bytes()
manifest=json.loads(Path('max-distance-manifest.json').read_text())
assert hashlib.sha256(data).hexdigest()==manifest['input_sha256']
assert len(data)==manifest['input_bytes']
assert hashlib.sha256(expected).hexdigest()==manifest['decoded_sha256']
assert len(expected)==manifest['decoded_bytes']==32771
assert data[:2]==bytes.fromhex('7801')
assert data[2]==0  # nonfinal stored block and byte alignment
n=int.from_bytes(data[3:5],'little')
n_complement=int.from_bytes(data[5:7],'little')
assert n==32768 and n ^ n_complement==65535
prefix=data[7:7+n]
assert hashlib.sha256(prefix).hexdigest()==manifest['literal_sha256']
fixed=data[7+n:-4]
# Read packed bits from a single little-endian integer; inspect the wire's
# Huffman bits as MSB-first code words without importing the writer.
word=int.from_bytes(fixed,'little')
pos=0
def take(nbits):
    global pos
    assert pos+nbits<=len(fixed)*8
    result=(word>>pos)&((1<<nbits)-1)
    pos+=nbits
    return result
def code(nbits):
    return int(f'{take(nbits):0{nbits}b}'[::-1],2)
assert take(3)==3 # BFINAL=1, BTYPE=01.
fixed_length_code=code(7)
assert fixed_length_code==1 # fixed canonical code for symbol 257
match_length=3
distance_code=code(5)
assert distance_code==29
extra=take(13)
assert extra==8191
distance=24577+extra
assert distance==32768
assert code(7)==0 # fixed literal/length end-of-block 256.
assert (pos+7)//8==len(fixed)
assert take(len(fixed)*8-pos)==0
assert int.from_bytes(data[-4:],'big')==zlib.adler32(expected)
assert expected==prefix+prefix[:match_length]
assert zlib.decompress(data)==expected
print(f'stored {n}, fixed final length {match_length}, distance symbol {distance_code}, extra {extra}, exact backward distance {distance}, output {len(expected)}')
