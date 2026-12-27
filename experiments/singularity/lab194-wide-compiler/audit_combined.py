import gzip,json,pathlib as P,hashlib,collections,sys
from independent_audit import verify
r=P.Path(__file__).resolve().parent; summary=collections.Counter(); ops=collections.Counter();seen=set();result=[]
# Audit actual emitted Program bytes; no reconstruction, no malformed execution.
# Full-family and positive/negative controls were checked on both routes; identical Program per route need only be audited once.
for name in ('full-family-cases','extension-controls','preregistered-cases','feature-cases','additional-controls-final'):
 path=r/'evidence'/f'{name}.16384.default.combined.stdout.gz';rows=list(map(json.loads,gzip.open(path,'rt')))
 for row in rows:
  p=row['program'];summary['source_rows']+=1
  if not p['admitted']:assert not p['functions'];summary['refused']+=1;continue
  digest=hashlib.sha256(json.dumps(p,sort_keys=True,separators=(',',':')).encode()).hexdigest()
  if digest in seen:summary['duplicate_program']+=1;continue
  seen.add(digest); checked=verify(p);assert checked['accepted'],(name,row['id'],checked['reason']);summary['distinct_programs']+=1
  for f in checked['functions']:
   summary['functions']+=1;summary['pcs']+=len(f['states']);summary['init_facts']+=sum(len(s['init']) for s in f['states']);summary['edges']+=f['edges'];ops.update(f['ops'])
  result.append(dict(cohort=name,id=row['id'],sha256=digest,functions=len(checked['functions']),pcs=sum(len(f['states']) for f in checked['functions'])))
print(json.dumps(dict(summary=summary,ops=ops,programs=result),indent=2,sort_keys=True))
