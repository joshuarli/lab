#!/usr/bin/env python3
"""Prior read-only exact input character-class screen; not XLD execution."""
import collections,hashlib,pathlib,struct,sys
p=pathlib.Path(sys.argv[1]);c=collections.Counter();mx=0
manifest=pathlib.Path(__file__).resolve().parent.parent/'phase5_elf_header/object.manifest.tsv'
for row in manifest.read_text().splitlines():
 n,size,sha=row.split('\t'); d=(p/n).read_bytes();assert len(d)==int(size) and hashlib.sha256(d).hexdigest()==sha
 assert d[:6]==b'\x7fELF\x02\x01';shoff=struct.unpack_from('<Q',d,40)[0]; ent,num,idx=struct.unpack_from('<HHH',d,58);assert ent==64 and num>0
 h=[struct.unpack_from('<IIQQQQIIQQ',d,shoff+i*ent) for i in range(num)]
 def names(table,offsets):
  global mx
  for at in offsets:
   if not at:continue
   raw=table[at:table.index(0,at)];c['count']+=1;c['bytes']+=len(raw);mx=max(mx,len(raw));c['ascii']+=raw.isascii();c['lookalike_raw']+=b'\xef\x9e' in raw or b'\xef\x9f' in raw
   try:raw.decode('utf8');c['utf8']+=1
   except UnicodeDecodeError:c['invalid']+=1
 def data(row):return d[row[4]:row[4]+row[5]]
 names(data(h[idx]),[x[0] for x in h]);
 for x in h:
  if x[1]==2:names(data(h[x[6]]),[struct.unpack_from('<I',d,x[4]+i)[0] for i in range(0,x[5],x[9])])
print(dict(c), 'max',mx)
