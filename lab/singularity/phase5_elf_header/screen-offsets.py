#!/usr/bin/env python3
"""Read-only exact ELF64 input-offset census; not an XLD execution or timing."""
import collections
import hashlib
from pathlib import Path
import struct
import sys
p=Path(sys.argv[1]); stats=collections.Counter(); manifest=Path(__file__).with_name('object.manifest.tsv')
for line in manifest.read_text().splitlines():
    name,size,sha=line.split('\t'); data=(p/name).read_bytes()
    assert len(data)==int(size) and hashlib.sha256(data).hexdigest()==sha and data[:6]==b'\x7fELF\x02\x01'
    off=struct.unpack_from('<Q',data,40)[0]; ents,num,idx=struct.unpack_from('<HHH',data,58); assert ents==64 and num>0
    headers=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*ents) for i in range(num)]
    names=collections.Counter(h[0] for h in headers if h[0]); stats.update(section_calls=sum(names.values()),section_unique=len(names),sections=num,section_zeros=num-sum(names.values()))
    for h in headers:
        if h[1]!=2: continue
        begin,count,width=h[4],h[5],h[9]; assert width==24 and count%width==0
        names=collections.Counter(struct.unpack_from('<I',data,begin+i)[0] for i in range(0,count,width)); zeros=names.pop(0,0)
        stats.update(symbol_calls=sum(names.values()),symbol_unique=len(names),symbol_zeros=zeros,symbols=count//width)
print(dict(stats))
