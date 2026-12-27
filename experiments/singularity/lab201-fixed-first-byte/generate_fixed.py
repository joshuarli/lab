#!/usr/bin/env python3
import itertools,json,sys
from pathlib import Path
# independent ordered byte matching: not candidate's first-byte prefilter.
words=['','a','ab','abc','b','雪','雪a','\0','E>>','E>','>=','>','>>','rx"','r"','e"']
spec_lists=[[], *[[w] for w in words],*[[a,b] for a,b in itertools.product(words,repeat=2)],['','ab','a'],['ab','a',''],['a','ab',''],['E>>','E>'],['E>','E>>'],['>=','>>','>'],['>','>=','>>'],['rx"','r"','e"']]
sources=['','a','ab','abc','b','雪','雪a','a雪','\0','a\0b','E>>','E>','E','>=','>','>>','rx"','r"','e"','雪E>>']
rows=[]
for source in sources:
 b=source.encode()
 for pos in [-9223372036854775808,-1,*range(len(b)+2),9223372036854775807]:
  for idx,ls in enumerate(spec_lists):
   # Every ordered pair has a direct first- and second-spelling witness and a mismatch at byte zero;
   # all singleton/empty and explicit precedence controls cross every source/offset.
   if 17<=idx<273 and not (pos==0 and source in (ls[0],ls[1],'a\0b')):continue
   specs=[dict(text=w,tag=i+100) for i,w in enumerate(ls)]
   want=next((i['tag'] for i in specs if not i['text'] or (0<=pos<len(b) and b[pos:].startswith(i['text'].encode()))),None)
   rows.append(dict(id=f'fixed-{len(rows)}',source=source,offset=pos,specs=specs,want=want))
print(json.dumps(rows,ensure_ascii=False,separators=(',',':')))
