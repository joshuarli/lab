import json, re, pathlib, hashlib
s=pathlib.Path('shuf-source.xsh').read_text()
start=s.index('pure parse_wide_integer')
end=s.index('# Records of',start)
family=s[start:end]
decls={name:re.search(r'^type '+name+r' = .*$',s,re.M).group(0)+'\n' for name in ['WideDraw','WideSum']}
names=['parse_wide_integer','wide_less','wide_add','wide_subtract','wide_bit_length','wide_draw','wide_to_decimal']
# Exact function text from start through closing top-level brace.
funcs={name:re.search(r'^pure '+name+r'\(.*?^\}\n',family,re.M|re.S).group(0) for name in names}
def limbs(x):
 return list(x.to_bytes(8,'big'))
def fixture_source(subset,out,body):
 prefix=''.join(decls[n] for n in ['WideDraw','WideSum'] if n in subset)
 prefix+='\n'.join(funcs[n] for n in names if n in subset)
 obs='print (json.encode(main())?)' if out not in ['Int','Bool'] else 'print main()'
 return f'{prefix}\npure main() -> {out} {{\n  {body}\n}}\n{obs}\n'
cases=[]
def add(id,subset,out,body,oracle):
 cases.append(dict(id=id,source=fixture_source(subset,out,body),expected=oracle))
MAX=2**64-1
for a,b in [(0,1),(MAX,1),(2**63,2**63-1),(255,256)]:
 tag=f'{a}-{b}'
 add('less-'+tag,['wide_less'],'Bool',f'wide_less({limbs(a)}, {limbs(b)})',a<b)
 add('add-'+tag,['WideSum','wide_add'],'WideSum',f'wide_add({limbs(a)}, {limbs(b)})',dict(value=limbs((a+b)&MAX),overflow=a+b>MAX))
 add('sub-'+tag,['wide_subtract'],'List[Int]',f'wide_subtract({limbs(a)}, {limbs(b)})',limbs((a-b)&MAX))
for a in [0,1,255,256,2**63,MAX]:
 add('bits-'+str(a),['wide_bit_length'],'Int',f'wide_bit_length({limbs(a)})',a.bit_length())
for text in ['0','0001',str(MAX),str(MAX+1),'12x','']:
 expected=limbs(int(text)) if re.fullmatch(r'[0-9]+',text) and int(text)<=MAX else None
 # bool wrapper: preserve the nominal result as an internal observation; no decoder shortcut.
 exp='null' if expected is None else str(expected)
 add('parse-'+repr(text),['parse_wide_integer'],'Bool',f'parse_wide_integer({json.dumps(text)}) == {exp}',True)
for a in [0,1,256,2**63,MAX]:
 add('decimal-'+str(a),['wide_bit_length','wide_to_decimal'],'Bool',f'wide_to_decimal({limbs(a)}) == {json.dumps(str(a))}',True)
def draw(window,at,count):
 bits=(count-1).bit_length(); nb=(bits+7)//8
 while at+nb<=len(window):
  val=int.from_bytes(window[at:at+nb],'big') & ((1<<bits)-1); at+=nb
  if val<count: return dict(value=limbs(val),pos=at,ok=True)
 return dict(value=limbs(0),pos=at,ok=False)
for name,window,at,count in [('zero-bit',b'',0,1),('reject-then-accept',bytes([255,2]),0,3),('exhaustion',bytes([255]),0,3),('position',bytes([99,4]),1,5),('full-width',bytes([0xFF]*8+[0]*8),0,MAX)]:
 # Bytes literal via \xNN to preserve raw input bytes
 w='b"'+''.join('\\x%02x'%x for x in window)+'"'
 add('draw-'+name,['WideDraw','wide_subtract','wide_bit_length','wide_less','wide_draw'],'WideDraw',f'wide_draw({w}, {at}, {limbs(count)})',draw(window,at,count))
whole=decls['WideDraw']+decls['WideSum']+'\n'+family+'\npure main() -> Int {\n  wide_bit_length(wide_add([0,0,0,0,0,0,0,255], [0,0,0,0,0,0,0,1]).value)\n}\nprint main()\n'
cases.append(dict(id='whole-seven',source=whole,expected=9))
pathlib.Path('preregistered-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\n')
print('COUNT',len(cases),'FAMILY',hashlib.sha256(family.encode()).hexdigest(),len(family.encode()),'whole',len(whole.encode()))
for n,v in funcs.items():
 print(n,len(v.encode()),hashlib.sha256(v.encode()).hexdigest())
