import pathlib,hashlib,json,re,tarfile,collections,struct
P=pathlib.Path
W=P.cwd()/'lab117-emission-census'
manifest=json.loads((W/'inputs.json').read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def read_row(row):
 p=P(row['path']); b=p.read_bytes()
 assert len(b)==row['size'] and sha(b)==row['sha256'],str(p)
 return b
# Verify all inputs and decode only source-defined format.
for r in manifest['sources'].values():read_row(r)
for r in manifest['emitters'].values():read_row(r)
def archive(path,prefix):
 rows={}
 with tarfile.open(path,'r:gz') as t:
  for member in t.getmembers():
   if member.isfile():
    assert member.name.startswith(prefix+'/'),member.name
    key=member.name[len(prefix)+1:]
    assert key not in rows
    rows[key]=t.extractfile(member).read()
 return rows
xts=archive('singularity-b-qual/xts.tgz','xts-296bb3346211fa91a6b28aeca644ea636430ac5c')
xld=archive('singularity-b-qual/xld.tgz','xld-a18d27b6dd885f487a7a7d65623753e9f6183bae')
roots={'xts':P.cwd()/'singularity-b-qual/xts4201-src','xld':P('/tmp/xld-native-admission.uAzqV2')}
archives={'xts':xts,'xld':xld}
def decode_sources(b,family):
 i=0; rows=[]; names=set()
 def take():
  nonlocal i
  assert i+8<=len(b)
  n=int.from_bytes(b[i:i+8],'little');i+=8
  assert i+n<=len(b)
  s=b[i:i+n];i+=n;s.decode('utf-8')
  return s
 while i<len(b):
  name=take().decode('utf-8'); text=take()
  assert name not in names,name; names.add(name)
  pref=str(roots[family])+'/'
  if name.startswith(pref):
   rel=name[len(pref):]; assert rel in archives[family] and archives[family][rel]==text,name
   origin='project-archive-exact'
  elif name.startswith('<') and name.endswith('>'):
   origin='embedded-or-nonproject'
  else:
   origin='unverified-nonproject'
  rows.append({'name':name,'text_bytes':len(text),'text_sha256':sha(text),'origin':origin})
 assert i==len(b)
 return rows
# Same emitted line grammar as translate.rs, no arbitrary Rust parser claims.
fnstart=re.compile(rb'^fn xsh_(\d+)_([A-Za-z0-9_]+)\(',re.M)
close=re.compile(rb'^}\n',re.M)
dispatch=re.compile(rb'^pub const NATIVE: &\[Native<Image>\] = &\[\n',re.M)
entrypat=re.compile(rb'^    Native \{ index: (\d+), name: ("(?:\\.|[^"\\])*"), depth: (\d+), fallible: (true|false), run: .*? \},\n',re.M)
decl=re.compile(rb'^    (shape|constant|check)(\d+): (Shape<(\d+)>|V|Requirement),\n',re.M)
init=re.compile(rb'^            (shape|constant|check)(\d+): (.+),\n',re.M)
mask=re.compile(rb'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/',re.S)
atpat=re.compile(rb'\bAt\((\d+), (\d+), (\d+)\)')
methodpat=re.compile(rb'\brt\.([A-Za-z_][A-Za-z0-9_]*)\(')
def int_list(v):
 if not v.startswith(b'V::list(vec![') or not v.endswith(b'])'):return None
 inside=v[len(b'V::list(vec!['):-2]
 pieces=inside.split(b', ')
 vals=[]
 for e in pieces:
  m=re.fullmatch(rb'V::int\((-?\d+)_i64\)',e)
  if not m:return None
  vals.append(int(m[1]))
 return vals
def literal_src(name):
 u=xts['src/scanner/unicode.xsh']
 p=re.search(rb'\bconst '+name.encode()+rb' = (\[([^\]]*)\])',u)
 assert p and re.fullmatch(rb'[\d,\s]+',p[2])
 return [int(v) for v in re.findall(rb'\d+',p[2])],len(p[1]),sha(p[1])
def analyze(name,data):
 family='xts' if name.startswith('xts') else 'xld'
 b=read_row(data['code']);b.decode('utf-8')
 image=read_row(data['image'])
 sources=decode_sources(read_row(data['sources']),family)
 entry='dev/scanner-oracle.xsh' if name.startswith('xts-oracle') else ('src/xts.xsh' if family=='xts' else 'src/main.xsh')
 assert sources[0]['name']==str(roots[family]/entry) and sources[0]['origin']=='project-archive-exact'
 out=read_row(data['stdout']).decode('utf-8').splitlines()
 assert not read_row(data['stderr'])
 term=re.fullmatch(r'compiled: (\d+) of (\d+) functions',out[-1]);assert term
 admitted,total=map(int,term.groups())
 assert len(out[:-1])==total-admitted and all(x.startswith('interpreted: ') for x in out[:-1])
 d=list(dispatch.finditer(b));assert len(d)==1
 disp=d[0].start()
 defs=list(fnstart.finditer(b)); assert len(defs)==admitted and len(set(int(m[1]) for m in defs))==admitted
 entries=list(entrypat.finditer(b,disp)); assert len(entries)==admitted
 ent={int(m[1]):{'name':json.loads(m[2].decode()),'depth':int(m[3]),'fallible':m[4]==b'true','bytes':len(m[0])} for m in entries}
 assert len(ent)==admitted and set(ent)==set(int(m[1]) for m in defs)
 # Verify entry list fully parsed, all rows order.
 assert b[d[0].end():disp+len(b[disp:])]==b''.join(m[0] for m in entries)+b'];\n',name
 prefix=b[:defs[0].start()]
 declarations={(m[1].decode(),int(m[2])):int(m[4]) if m[4] else None for m in decl.finditer(prefix)}
 assert len(declarations)==len(list(decl.finditer(prefix)))
 physical_fields=len(declarations)
 if name.endswith('-mir'):
  # Exact source-defined MIR formatting: per-shape let, ordered vector push
  # statements, then shorthand. No change to initializer payload grammar.
  assert all(k=='shape' for k,i in declarations),name
  shapes=list(re.finditer(rb'^        let shape(\d+) = (.+);\n',prefix,re.M))
  inits={('shape',int(m[1])):(m[0],m[2]) for m in shapes}
  assert len(inits)==len(shapes) and set(declarations)==set(inits),name
  shorthands=[int(x) for x in re.findall(rb'^            shape(\d+),\n',prefix,re.M)]
  assert shorthands==sorted(i for k,i in declarations),name
  for k,vec,ty in [('constant',b'constants',b'V'),('check',b'checks',b'Requirement')]:
   fields=re.findall(rb'^    '+vec+rb': Vec<'+ty+rb'>,\n',prefix,re.M)
   capacity=re.findall(rb'^        let mut '+vec+rb' = Vec::with_capacity\((\d+)\);\n',prefix,re.M)
   pushes=list(re.finditer(rb'^        '+vec+rb'\.push\((.+)\);\n',prefix,re.M))
   shorthand=re.findall(rb'^            '+vec+rb',\n',prefix,re.M)
   if pushes:
    assert len(fields)==len(capacity)==len(shorthand)==1 and int(capacity[0])==len(pushes),name
    physical_fields+=1
    for i,m in enumerate(pushes):
     declarations[(k,i)]=None
     inits[(k,i)]=(m[0],m[1])
   else:
    assert not fields and not capacity and not shorthand,name
 else:
  matches=list(init.finditer(prefix))
  inits={(m[1].decode(),int(m[2])):(m[0],m[3]) for m in matches}
  assert len(inits)==len(matches)
 assert set(declarations)==set(inits)
 led={k:{'count':0,'initializer_bytes':0} for k in ['shape','constant','check']}
 arities=collections.Counter(); init_rows=[]; link_literals=[]; numeric_lists=[]
 for (k,i),(line,v) in inits.items():
  size=len(line);led[k]['count']+=1;led[k]['initializer_bytes']+=size
  init_rows.append({'kind':k,'index':i,'bytes':size,'value_bytes':len(v),'value_sha256':sha(v)})
  if k=='shape': arities[str(declarations[(k,i)])]+=1
  vals=int_list(v) if k=='constant' else None
  if vals is not None:
   numeric_lists.append({'index':i,'bytes':size,'value_bytes':len(v),'elements':len(vals),'distinct_values':len(set(vals)),'value_sha256':sha(v)})
   if family=='xts':
    for lit in ['starts','parts']:
     srcvals,srcbytes,srcsha=literal_src(lit)
     if vals==srcvals:
      link_literals.append({'name':lit,'index':i,'count':len(vals),'source_bracket_bytes':srcbytes,'source_bracket_sha256':srcsha,'emitted_value_bytes':len(v),'emitted_initializer_bytes':size,'emitted_value_sha256':sha(v),'scalar_wrapper_sites':len(vals)})
 # Code spans exact; inner emit brackets have indentation; no function-body brace guessing beyond grammar from generator.
 functions={};interstitial=[];at_all=collections.Counter();at_bad=[];methods=collections.Counter();clone=own=calls=0
 group=collections.defaultdict(lambda:{'functions':0,'code_bytes':0})
 for j,m in enumerate(defs):
  limit=defs[j+1].start() if j+1<len(defs) else disp
  ends=list(close.finditer(b,m.end(),limit));assert len(ends)==1,(name,m[1],len(ends))
  end=ends[0].end();seg=b[m.start():end]
  interstitial.append(b[end:limit])
  i=int(m[1]); assert i in ent
  origin=[x['name'] for x in sources if ent[i]['name'].startswith(x['name']+'.')]
  source=max(origin,key=len) if origin else 'unmatched'
  group[source]['functions']+=1;group[source]['code_bytes']+=len(seg)
  # Remove signature line plus quoted strings/comment tokens, not full Rust op IR.
  body=seg.split(b'\n',1)[1]
  clean=mask.sub(b' ',body)
  sites=collections.Counter(k.decode() for k in methodpat.findall(clean))
  ats=[tuple(map(int,x)) for x in atpat.findall(clean)]
  for a in ats:
   idx,lo,hi=a
   if not (idx<len(sources) and lo<=hi<=sources[idx]['text_bytes']):at_bad.append({'function':i,'at':a})
  at_all.update(ats);methods.update(sites)
  c=len(re.findall(rb'\.clone\(',clean)); o=len(re.findall(rb'\.to_owned\(',clean)); q=len(fnstart.findall(b''))+len(re.findall(rb'\bxsh_\d+_[A-Za-z0-9_]+\(',clean))
  clone+=c;own+=o;calls+=q
  functions[str(i)]={**ent[i],'code_bytes':len(seg),'source':source,'at_sites':len(ats),'rt_sites':sum(sites.values()),'direct_call_sites':q,'clone_sites':c,'to_owned_sites':o,'code_sha256':sha(seg)}
 nfun=sum(x['code_bytes'] for x in functions.values())
 inter=b''.join(interstitial)
 assert len(prefix)+nfun+len(inter)+len(b[disp:])==len(b)
 return {'admitted':admitted,'refused':total-admitted,'total_functions':total,'bytes':{'rust_total':len(b),'prefix':len(prefix),'functions':nfun,'dispatch':len(b[disp:]),'interstitial':len(inter),'interstitial_nonwhitespace':len(inter.strip()),'embedded_image':len(image),'serialized_sources':data['sources']['size']},'source_count':len(sources),'project_source_count':sum(r['origin']=='project-archive-exact' for r in sources),'project_text_bytes':sum(r['text_bytes'] for r in sources if r['origin']=='project-archive-exact'),'sources':sources,'image_prefix_declarations':led,'actual_struct_fields':physical_fields,'shape_arities':dict(arities),'top_initializers':sorted(init_rows,key=lambda r:r['bytes'],reverse=True)[:12],'numeric_lists':numeric_lists,'source_literal_links':link_literals,'functions':functions,'group':dict(group),'lexical':{'runtime_method_sites':dict(methods),'all_runtime_sites':sum(methods.values()),'at_sites':sum(at_all.values()),'unique_at_tuples':len(at_all),'repeated_at_sites':sum(at_all.values())-len(at_all),'unverified_at':at_bad,'direct_call_sites':calls,'clone_sites':clone,'to_owned_sites':own}}
results={}
for name,row in manifest['packages'].items():
 print('census',name,flush=True)
 results[name]=analyze(name,row)
comparisons={}
for base in ['xts-oracle','xts-cli','xld-cli']:
 a=results[base]
 for arm in ['mir','balias']:
  other=base+'-'+arm;b=results[other]
  for key in ['image','sources']: assert manifest['packages'][base][key]['sha256']==manifest['packages'][other][key]['sha256']
  ak=set(a['functions']);bk=set(b['functions']);common=ak&bk
  assert all(a['functions'][i]['name']==b['functions'][i]['name'] for i in common)
  if arm=='mir':
   assert ak==bk and manifest['packages'][base]['stdout']['sha256']==manifest['packages'][other]['stdout']['sha256']
   assert all((a['functions'][i]['depth'],a['functions'][i]['fallible'])==(b['functions'][i]['depth'],b['functions'][i]['fallible']) for i in common)
  comparisons[other]={'common_count':len(common),'added_ids':sorted(bk-ak,key=int),'removed_ids':sorted(ak-bk,key=int),'common_code_bytes_base':sum(a['functions'][i]['code_bytes'] for i in common),'common_code_bytes_candidate':sum(b['functions'][i]['code_bytes'] for i in common),'added_code_bytes':sum(b['functions'][i]['code_bytes'] for i in bk-ak),'removed_code_bytes':sum(a['functions'][i]['code_bytes'] for i in ak-bk),'same_exact_function_code':sum(a['functions'][i]['code_sha256']==b['functions'][i]['code_sha256'] for i in common)}
(W/'results.json').write_text(json.dumps({'schema':1,'results':results,'comparisons':comparisons},sort_keys=True,indent=2)+'\n')
for name,r in sorted(results.items()):
 print(name,r['admitted'],r['total_functions'],r['bytes'],r['source_count'],r['project_source_count'],r['image_prefix_declarations'],r['source_literal_links'],r['lexical']['at_sites'],r['lexical']['unique_at_tuples'],len(r['lexical']['unverified_at']))
print('comparisons',comparisons)

