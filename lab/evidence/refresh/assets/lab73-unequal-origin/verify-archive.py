"""Reassemble canonical semantic plans only; do not materialize images."""
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1])
def read(n):return json.loads((p/n).read_text())
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
s=read('summary.json')
for c,row in s['plans'].items():
    m=read(c+'-header.json')
    m['symbol_partition']=[v for n in range(1,row['symbol_files']+1) for v in read(c+'-symbols-'+str(n)+'.json')]
    m['edges']=sorted([[k,role,site,dest] for n in range(1,row['edge_files']+1) for (k,role,dest),sites in read(c+'-edges-'+str(n)+'.json') for site in sites],key=canon)
    assert len(m['edges'])==row['edges']
    assert hashlib.sha256(canon(m)).hexdigest()==row['sha'] and m['activation'] is False
    print(c,row['edges'],row['sha'],'HOLD')
