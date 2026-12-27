"""Reconstruct only the archived model plan, never an XSH image."""
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1])
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def read(n):return json.loads((p/n).read_text())
s=read('summary.json')
for c in ('xts','xld','fixture'):
    row=s[c];m=read(c+'-header.json')
    m['symbol_partition']=[v for i in range(1,row['symbol_files']+1) for v in read(c+'-symbols-'+str(i)+'.json')]
    m['edges']=sorted([[k,role,site,dest] for i in range(1,row['edge_files']+1) for (k,role,dest),sites in read(c+'-edges-'+str(i)+'.json') for site in sites],key=canon)
    assert len(m['edges'])==row['edges']
    assert sha(canon(m))==row['plan_sha']==row['A']['plan_sha']==row['B']['plan_sha']
    assert m['activation'] is False and row['comparison']['canonical_plan_equal']
    print(c,len(m['edges']),row['plan_sha'],'HOLD')
