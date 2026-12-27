"""Independent frozen byte-prefix oracle, ordinary valid UTF-8 strings."""
import itertools
import json
from pathlib import Path
import sys

short = ['','a','b','ab','ba','aaa','a"','rx"','fp"','E>>','\r\n','\0','a\0b','雪','é','é雪','😀','雪x','x雪','é\0','a😀b']
suffixes = ['','a','b','aa','ab','ba','b"','rx"','fp"','E>','E>>','\n','\r\n','\0','a\0','\0b','雪','é','é雪','😀','雪x','x雪','a😀b','x','"','abcdef']
rows=[]
for source,suffix in itertools.product(short,suffixes):
    raw=source.encode(); word=suffix.encode()
    offsets=sorted(set([-2,-1,0,1,2,len(raw),len(raw)+1,-(1<<63),(1<<63)-1,*range(len(raw)+1)]))
    for off in offsets:
        want=not word or (0<=off<=len(raw)-len(word) and raw[off:off+len(word)]==word)
        rows.append(dict(id=f'p{len(rows)}',source=source,offset=off,suffix=suffix,want=want))
Path(sys.argv[1]).write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n')
print(len(rows),sum(x['want'] for x in rows),sum(not x['want'] for x in rows))
