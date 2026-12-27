import hashlib,struct,pathlib,json,collections,ctypes
ARCHIVES=[
('/usr/lib/x86_64-linux-gnu/libc.a','libc'),
('/usr/lib/gcc/x86_64-linux-gnu/14/libgcc.a','libgcc'),
('/usr/lib/gcc/x86_64-linux-gnu/14/libstdc++.a','libstdcpp'),
]
def ar_members(b):
 assert b[:8]==b'!<arch>\n'
 at=8; names=None
 while at<len(b):
  h=b[at:at+60]; assert len(h)==60 and h[58:60]==b'`\n'
  name=h[:16].decode('ascii').rstrip(); size=int(h[48:58]); a=b[at+60:at+60+size]; assert len(a)==size
  at+=60+size+(size%2)
  if name=='//':names=a;continue
  if name in ['/','/SYM64/']:continue
  if name.startswith('/'):
   assert names is not None and name[1:].isdigit()
   o=int(name[1:]); e=names.find(b'/\n',o);assert e>=o;name=names[o:e].decode()
  else:name=name.rstrip('/')
  yield name,a
 assert at==len(b)
def sections(b):
 assert b[:6]==b'\x7fELF\x02\x01',b[:8]
 h=struct.unpack_from('<HHIQQQIHHHHHH',b,16); assert h[0]==1 and h[1]==62
 off,ents,n,si=h[5],h[10],h[11],h[12]; assert ents==64 and off+64<=len(b)
 get=lambda i:struct.unpack_from('<IIQQQQIIQQ',b,off+64*i)
 n=n or get(0)[5]; si=si if si!=65535 else get(0)[6]; assert 0<si<n and off+n*64<=len(b)
 ss=[get(i) for i in range(n)]; st=ss[si]; raw=b[st[4]:st[4]+st[5]];assert len(raw)==st[5]
 rel_targets={s[7] for s in ss if s[1] in(4,9) and s[5]>0}
 for i,s in enumerate(ss):
  no,kind,flags,addr,at,size,link,info,align,entsize=s
  if not flags&16 or flags&1024 or kind!=1 or entsize<=0 or size<=0 or size%entsize or i in rel_targets:continue
  assert no<len(raw); e=raw.find(b'\0',no);assert e>=no;name=raw[no:e].decode()
  data=b[at:at+size]
  if len(data)!=size:continue
  if name.startswith('.rodata.'):
   name=f'.rodata.str{entsize}.{align}' if flags&32 else f'.rodata.cst{entsize}'
  key=(flags,kind,entsize,name)
  if flags&32:
   start=0; parts=[]
   while start<len(data):
    stop=start
    while stop<len(data) and data[stop:stop+entsize]!=b'\0'*entsize:stop+=entsize
    if stop>=len(data):parts=[];break
    parts.append(data[start:stop+entsize]);start=stop+entsize
  else:parts=[data[x:x+entsize] for x in range(0,len(data),entsize)]
  yield key,parts
def sha(x):return hashlib.sha256(x).hexdigest()
def nbuckets(n):
 x=1
 while x<max(1,n*3//2):x*=2
 return max(16384,x)
xx=ctypes.CDLL('/lib/x86_64-linux-gnu/libxxhash.so.0')
xx.XXH3_64bits.argtypes=(ctypes.c_void_p,ctypes.c_size_t)
xx.XXH3_64bits.restype=ctypes.c_uint64
def oracle(data,nb):
 slots=[-1]*nb;shard=nb//64
 for eid,item in enumerate(data):
  h=xx.XXH3_64bits(item,len(item));begin=h&(nb-1);start=begin-begin%shard
  for step in range(256):
   at=start+(begin+step)%shard
   if slots[at]<0:slots[at]=eid;break
  else:return None
 return slots
report=[];cases=[]
for path,tag in ARCHIVES:
 b=pathlib.Path(path).read_bytes(); cohorts=collections.OrderedDict();cnt=0;parts_n=0
 for name,obj in ar_members(b):
  cnt+=1
  for key,parts in sections(obj):
   parts_n+=len(parts); group=cohorts.setdefault(key,{})
   for content in parts:group.setdefault(content,None)
 rows=[(k,len(v)) for k,v in cohorts.items()]
 assert rows
 k,entries=max(cohorts.items(),key=lambda x:len(x[1]))
 total=len(entries); chosen=list(entries)[:4096]
 n=nbuckets(len(chosen)); result=oracle(chosen,n)
 report.append(dict(tag=tag,archive_sha256=sha(b),bytes=len(b),members=cnt,groups=len(rows),occurrences=parts_n,total_distinct=sum(x[1] for x in rows),largest_key=k,largest_distinct=total,selected=len(chosen),nbuckets=n,oracle_placed=None if result is None else sum(x>=0 for x in result),group_sizes=rows))
 cases.append(dict(tag=tag,data=[x.hex() for x in chosen],entries=list(range(len(chosen))),nbuckets=n,expected=result))
pathlib.Path('cohort-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
pathlib.Path('cases.json').write_text(json.dumps(cases,separators=(',',':'))+'\n')
for x in report:
 print({k:v for k,v in x.items() if k!='group_sizes'})
