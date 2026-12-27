import json,collections,hashlib,pathlib,re,sys
root=pathlib.Path(sys.argv[1]); lex=(root/'candidate/lexer.xsh').read_bytes()
expected={'raw_forms':None,'error_redirects':None,'punctuation':None}
for name in expected:
 line,=re.findall(rb'^const '+name.encode()+rb' = \[(.*)\]$',lex,re.M)
 specs=[(json.loads(t),int(tag)) for t,tag in re.findall(rb'Fixed\(text: ("(?:\\.|[^"\\])*"), tag: (\d+)\)',line)]
 assert specs and len({text for text,_ in specs})==len(specs)
 assert all(text and text.isascii() for text,tag in specs)
 buckets=collections.defaultdict(list)
 for text,tag in specs: buckets[ord(text[0])].append((text,tag))
 expected[name]={'count':len(specs),'max_bucket':max(map(len,buckets.values())),'buckets':{str(k):v for k,v in buckets.items()}}
 # Every strict prefix is after the longer spelling in source order;
 # stable partition by first byte preserves first matching choice exactly.
 for i,(a,_) in enumerate(specs):
  for j,(b,_) in enumerate(specs):
   if i!=j and b.startswith(a): assert j<i,(name,a,b)
print('table',[(name,item['count'],item['max_bucket'],item['buckets']) for name,item in expected.items()])
profiles=[]
for f in sorted((root/'evidence').glob('*B*.profile.json')):
 p=json.loads(f.read_text()); sites=p['sites']; edges=p['edges']
 assert p['complete'] and p['execution_status']==0 and p['completeness']['dropped']==0 and p['completeness']['omitted_path_calls']==0
 pi,=[i for i,s in enumerate(sites) if s['name']=='prefix_at' and s['call_site_span']['file']=='lexer.xsh' and s['call_site_span']['start']==2743]
 ps=sites[pi];parents=[e for e in edges if e['callee']==pi]
 assert len(parents)==3 and sum(e['calls'] for e in parents)==ps['calls']
 by={}
 for edge in parents:
  s=sites[edge['caller']];span=s['call_site_span'];expr=lex[span['start']:span['end']].decode()
  assert s['name']=='fixed_at'; name,=re.findall(r', (\w+)\)',expr)
  assert name in expected
  maximum=s['calls']*expected[name]['max_bucket']
  by[name]={'parent_calls':s['calls'],'actual_prefix_calls':edge['calls'],'max_first_byte_bucket_calls':maximum,
            'conservative_impossible_prefix_checks':max(0,edge['calls']-maximum)}
 # Check exact parent-only edge attribution, no recursive or nested prefix families.
 assert all(sites[e['caller']]['name']!='prefix_at' for e in edges if sites[e['callee']]['name']=='prefix_at')
 all_prefix=sum(x['alloc_bytes'] for x in sites if x['name']=='prefix_at')
 rootstats_file=f.with_name(f.name.replace('.profile.json','.stats.json'))
 stats=json.loads(rootstats_file.read_text())
 # Receipt schema selected explicitly source file inspect below.
 print(f.name, 'statskeys',list(stats))
 profiles.append({'profile':f.name,'profile_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'fixed_prefix_calls':ps['calls'],'fixed_prefix_inclusive_alloc_bytes':ps['alloc_bytes'],'fixed_prefix_inclusive_alloc_events':ps['alloc_count'],'all_prefix_inclusive_alloc_bytes':all_prefix,'by':by,'guaranteed_impossible_checks_lower_bound':sum(v['conservative_impossible_prefix_checks'] for v in by.values()),'runtime_stats':stats})
pathlib.Path('scout.json').write_text(json.dumps({'ordered_tables':expected,'profiles':profiles},indent=2)+'\n')
for row in profiles:
 print(row['profile'],row['fixed_prefix_calls'],row['fixed_prefix_inclusive_alloc_bytes'],row['fixed_prefix_inclusive_alloc_events'],row['guaranteed_impossible_checks_lower_bound'],row['by'])
