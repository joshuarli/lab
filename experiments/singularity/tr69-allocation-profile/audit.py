"""Read-only attribution of exact actual A/A profile; no runtime."""
from pathlib import Path
import hashlib,json,collections
p=Path(__file__).resolve().parent;e=p/'evidence-amended'
sha=lambda b:hashlib.sha256(b).hexdigest()
fields=('calls','alloc_bytes','alloc_count')
def spread(a,b):return 100*abs(a-b)/min(a,b) if min(a,b)>0 else 0 if a==b else None
def decode(l):
 d=json.loads((e/f'{l}.profile.json').read_bytes());r=json.loads((e/f'{l}.receipt.json').read_bytes())
 assert r['status']==0 and (e/f'{l}.stdout').read_bytes()==(p/'expected.stdout').read_bytes() and not (e/f'{l}.stderr').read_bytes()
 assert d['complete'] and d['execution_status']==0 and d['completeness']['dropped']==d['completeness']['omitted_path_calls']==0
 s=d['sites'];edges=d['edges'];ids=set(range(len(s)));assert all(x['caller'] in ids and x['callee'] in ids for x in edges)
 outgoing={i:{x['callee'] for x in edges if x['caller']==i} for i in ids}
 incoming={i:[x for x in edges if x['callee']==i] for i in ids}
 def reachable(i):
  seen=set();pending=list(outgoing[i])
  while pending:
   v=pending.pop()
   if v in seen:continue
   seen.add(v);pending+=list(outgoing[v]-seen)
  return seen
 def named(n):return [i for i,x in enumerate(s) if x['file']=='pipeline.xsh' and x['name']==n]
 roots={n:named(n) for n in ('compile','execute_mode','prepare_mode','run_prepared')}
 assert all(len(x)==1 for x in roots.values())
 roots={n:x[0] for n,x in roots.items()}
 assert not incoming[roots['compile']] and not incoming[roots['execute_mode']]
 assert incoming[roots['prepare_mode']]==[dict(caller=roots['execute_mode'],callee=roots['prepare_mode'],calls=69)]
 assert incoming[roots['run_prepared']]==[dict(caller=roots['execute_mode'],callee=roots['run_prepared'],calls=69)]
 phase={k:roots[k] for k in ('compile','prepare_mode','run_prepared')}
 assert all(s[i]['calls']==69 and not reachable(i).intersection(set(phase.values())-{i}) for i in phase.values())
 phase_reach={n:reachable(i)|{i} for n,i in phase.items()}
 collision={f'{a}/{b}':len(phase_reach[a]&phase_reach[b]) for a,b in [('compile','prepare_mode'),('compile','run_prepared'),('prepare_mode','run_prepared')]}
 selected=['aggregate_value','nested_read_field','nested_field_rows','read_field','field_value','flat','int_value','bool_value','binary','arithmetic','source_token_view','lex_flat','parse_local_tokens','generate_init','verify_init','authenticate_shape','verify_program','execute_function']
 site_rows={}
 for i,x in enumerate(s):
  if x['name'] not in selected:continue
  routes=[n for n,r in phase_reach.items() if i in r]
  row=dict(index=i,file=x['file'],name=x['name'],line=x['line'],**{k:x[k] for k in fields},phase_reachable=routes,recursive=i in reachable(i),incoming=incoming[i])
  if len(routes)==1:row['inclusive_share_pct']=100*x['alloc_bytes']/s[phase[routes[0]]]['alloc_bytes']
  site_rows[i]=row
 aggregate=named('aggregate_value')
 assert all('run_prepared' in [n for n,v in phase_reach.items() if i in v] for i in aggregate)
 assert all(not reachable(i).intersection(aggregate) for i in aggregate)
 aggregate_total={k:sum(s[i][k] for i in aggregate) for k in fields}
 aggregate_total['inclusive_share_pct']=100*aggregate_total['alloc_bytes']/s[phase['run_prepared']]['alloc_bytes']
 return dict(roots={n:dict(index=i,**{k:s[i][k] for k in fields},incoming=incoming[i]) for n,i in roots.items()},shared_graph_node_counts=collision,aggregate_nonrecursive_disjoint_site_sum=aggregate_total,sites=site_rows,profile_sha256=sha((e/f'{l}.profile.json').read_bytes()))
a,b=map(decode,('A1','A2'))
assert a['shared_graph_node_counts']==b['shared_graph_node_counts'] and a['roots'].keys()==b['roots'].keys() and a['sites'].keys()==b['sites'].keys()
for n,x in a['roots'].items():
 y=b['roots'][n];assert x['calls']==y['calls'] and x['incoming']==y['incoming']
 for k in ('alloc_bytes','alloc_count'):assert spread(x[k],y[k])<=2
for i,x in a['sites'].items():
 y=b['sites'][i];assert all(x[k]==y[k] for k in ('name','line','file','phase_reachable','recursive','incoming','calls'))
 for k in ('alloc_bytes','alloc_count'):assert spread(x[k],y[k])<=2,(i,k)
out=dict(A1=a,A2=b,qualification='all actual selected site/root byte and event repeats <=2%; graph sharing means not additive ownership; no source cause or avoidable allocation quantified')
(p/'attribution.json').write_text(json.dumps(out,indent=2)+'\n')
for n in a['roots']:
 print(n,{k:(a['roots'][n][k],b['roots'][n][k],spread(a['roots'][n][k],b['roots'][n][k])) for k in fields})
print('shared graph node counts',a['shared_graph_node_counts'])
print('aggregate disjoint inclusive',a['aggregate_nonrecursive_disjoint_site_sum'])
