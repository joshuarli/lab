import collections,hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1])
src={f.name:f.read_bytes() for f in (root/'candidate').glob('*.xsh')}
source={n:hashlib.sha256(v).hexdigest() for n,v in src.items() if n in ('lexer.xsh','numeric.xsh','parser.xsh','pipeline.xsh','schemas.xsh','control_parser.xsh','function_parser.xsh','measure.xsh')}
profiles=[]
for path in sorted((root/'evidence').glob('*B*.profile.json')):
 p=json.loads(path.read_text());s=p['sites'];edges=p['edges'];adj=collections.defaultdict(set)
 assert p['complete'] and p['execution_status']==0 and not p['completeness']['dropped'] and not p['completeness']['omitted_path_calls']
 for e in edges:adj[e['caller']].add(e['callee'])
 def reach(i):
  got=set();q=list(adj[i])
  while q:
   j=q.pop()
   if j in got:continue
   got.add(j);q.extend(adj[j])
  return got
 def get(name,file):
  return {i for i,x in enumerate(s) if x['name']==name and x['file']==file}
 def expr(i):
  c=s[i]['call_site_span']
  return src[c['file']][c['start']:c['end']].decode()
 def aggregate(ids):
  assert not any(reach(i)&ids for i in ids)
  return {'calls':sum(s[i]['calls'] for i in ids),'bytes':sum(s[i]['alloc_bytes'] for i in ids),'events':sum(s[i]['alloc_count'] for i in ids),'sites':[{**s[i],'id':i,'expr':expr(i)} for i in sorted(ids)]}
 direct={i for i in get('prefix_at','numeric.xsh') if s[i]['call_site_span']['file']=='lexer.xsh' and expr(i) in ['numeric.prefix_at(source, at, "b\\\"")','numeric.prefix_at(source, at, "p\\\"")','numeric.prefix_at(source, at, "g\\\"")']}
 assert len(direct)==3, [expr(i) for i in get('prefix_at','numeric.xsh')]
 scan=get('scan_number','numeric.xsh')
 scan_prefix={i for i in get('prefix_at','numeric.xsh') if s[i]['call_site_span']['file']=='numeric.xsh'}
 assert len(scan)==1 and len(scan_prefix)==3 and scan_prefix<=reach(next(iter(scan)))
 fixed=get('fixed_at','lexer.xsh')
 fixed_prefix={i for i in get('prefix_at','numeric.xsh') if s[i]['call_site_span']['file']=='lexer.xsh' and expr(i)=='numeric.prefix_at(source, at, item.text)'}
 assert len(fixed_prefix)==1 and any(fixed_prefix<=reach(i) for i in fixed)
 parser=get('parse_tokens','parser.xsh')
 supported=get('supported','parser.xsh')
 assert all(any(j in reach(i) for i in parser) for j in supported)
 auth=get('authenticate_shape','pipeline.xsh')
 keyword=get('keyword_id','lexer.xsh')
 atom=get('atom','parser.xsh')
 power=get('power','parser.xsh')
 # Deliberately do not add inclusive nested children across rows.
 top=direct|scan|fixed|parser|auth|keyword
 aggregate(top)
 groups={k:aggregate(v) for k,v in dict(direct_literal_prefix=direct,scan_number=scan,scan_prefix=scan_prefix,fixed_at=fixed,fixed_prefix=fixed_prefix,parser_parse_tokens=parser,parser_supported=supported,parser_atom=atom,parser_power=power,shape_authentication=auth,keyword=keyword).items()}
 f=path.with_name(path.name.replace('.profile.json','.stats.json'));stats=json.loads(f.read_text())
 assert stats['status']==0 and stats['tracking_active']
 whole=stats['execution']['alloc_bytes']
 for g in groups.values():g['whole_percent_ceiling']=100*g['bytes']/whole
 roots=set(range(len(s)))-{e['callee'] for e in edges}
 profiles.append({'file':path.name,'profile_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'stats_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'whole_plain_bytes':whole,'profile_root_bytes':sum(s[i]['alloc_bytes'] for i in roots),'groups':groups})
 print(path.name,whole,[(k,g['calls'],g['bytes'],round(g['whole_percent_ceiling'],3)) for k,g in groups.items()])
out={'sources_sha256':source,'profiles':profiles}
pathlib.Path('scout.json').write_text(json.dumps(out,indent=2)+'\n')
