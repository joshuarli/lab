import ast,hashlib,json,re,struct,sys
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
b=Path(sys.argv[1]).read_bytes();assert sha(b)=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
g=Path(sys.argv[2]).read_text();assert sha(g.encode())=='cabcc83c2dc44a0a06d74d80cb217ddd3bf2e1fd2abb2a2dac51dd85ce2d75b2'
generated=ast.literal_eval('b'+re.search(r'AlignedSymbolBytes\(\*b(".*?")\);',g)[1])
ranges=[(int(a),int(n),s) for a,n,s in re.findall(r'^    \((\d+), (\d+)\), // (.*)$',g,re.M)]
assert len(ranges)==2131
core=[s.encode() for a,n,s in ranges[:40]]
def unique(q):
    at=b.find(q)
    if at<0 or b.find(q,at+1)>=0:raise ValueError('missing or ambiguous static anchor')
    return at
def core_ranges():
    off=0;out=b''
    for name in core:out+=struct.pack('<IHxx',off,len(name));off+=len(name)
    return out
text_at=unique(b''.join(core));range_at=unique(core_ranges());names=[];offset=0
for i in range(65535):
    start,n,pad=struct.unpack_from('<IH2s',b,range_at+8*i)
    if start!=offset or n==0 or pad!=b'\0\0':break
    name=b[text_at+start:text_at+start+n]
    if len(name)!=n or not all(0x21<=c<0x7f for c in name):break
    names.append(name);offset+=n
assert names[:40]==core and len(names)==len(set(names)) and names[40:]==sorted(names[40:])
assert len(names)>40 and b.find(generated)<0
mask64=(1<<64)-1
def spelling_hash(name):
    h=len(name)
    for i in range(0,len(name),8):
        w=int.from_bytes(name[i:i+8],'little')
        h=((((h<<5)|(h>>59))&mask64)^w)*0x517cc1b727220a95&mask64
    return h>>32
rank=[0]*len(names)
for i,j in enumerate(sorted(range(len(names)),key=lambda j:names[j])):rank[j]=i
slots=1<<(2*len(names)-1).bit_length();table=[65535]*slots
for i,name in enumerate(names):
    slot=spelling_hash(name)&(slots-1)
    while table[slot]!=65535:slot=(slot+1)&(slots-1)
    table[slot]=i
ri=struct.pack('<'+'H'*len(rank),*rank);ta=struct.pack('<'+'H'*len(table),*table)
rank_at=unique(ri);table_at=unique(ta)
out={'binary_sha':sha(b),'generated_not_found_sha':sha(generated),'first_dynamic':len(names),'text_offset':text_at,'text_bytes':offset,'text_sha':sha(b[text_at:text_at+offset]),'ranges_offset':range_at,'ranges_sha':sha(b[range_at:range_at+8*len(names)]),'rank_offset':rank_at,'rank_sha':sha(ri),'hash_table_offset':table_at,'hash_table_sha':sha(ta),'table_slots':slots,'core_count':len(core),'names_sha':sha(b'\n'.join(names))}
print(json.dumps(out,indent=2));Path(sys.argv[3]).write_text(json.dumps(out,indent=2)+'\n')
