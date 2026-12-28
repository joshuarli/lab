import json
from pathlib import Path
cases=[]
def add(label,s,out,enabled=True,rust=False):
 cases.append(dict(label=label,input=s,expected=out,enabled=enabled,rust=rust))
cpp=lambda n:'_Z1f'+'P'*n+'i'
typ=lambda n:'int'+'*'*n
for n in (253,254,255):
 s=cpp(n);add(f'cpp-depth-{n}',s,'f('+typ(n)+')' if n<=254 else s)
s=cpp(254)+'P'*254+'i';add('cpp-sibling-254',s,'f('+typ(254)+', '+typ(254)+')')
s=cpp(254)+'P'*255+'i';add('cpp-second-refused',s,s)
s='_Z1f'+'K'*300+'i';add('cpp-iterative-qualifiers',s,'f(int'+' const'*300+')')
rust=lambda n:'_RIC1a'+'P'*n+'hE'
rtyp=lambda n:'*const '*n+'u8'
for n in (253,254,255):
 s=rust(n);add(f'rust-depth-{n}',s,'a::<'+rtyp(n)+'>' if n<=254 else s,True,True)
s='_RIC1a'+'P'*254+'h'+'P'*254+'hE';add('rust-sibling-254',s,'a::<'+rtyp(254)+', '+rtyp(254)+'>',True,True)
s='_RIC1a'+'P'*254+'h'+'P'*255+'hE';add('rust-second-refused',s,s,True,True)
s=cpp(254);add('disabled-cpp',s,s,False,False)
s=rust(254);add('disabled-rust',s,s,False,True)
Path('CASES.json').write_text(json.dumps(cases,indent=2)+'\n')
Path('EXPECTED.txt').write_text(''.join(x['label']+'\t'+x['expected']+'\n' for x in cases))
lines=['use src.demangle.demangle','proc main() {']
for x in cases:
 # Source literals are ASCII only; no formatting/template source injection.
 inp=json.dumps(x['input'])
 lines.append('  let name_'+x['label'].replace('-','_')+' = '+inp)
 lines.append('  print f"'+x['label']+'\\t{demangle.shown(name_'+x['label'].replace('-','_')+', '+str(x['enabled']).lower()+', '+str(x['rust']).lower()+')}"')
lines+=['}','main()']
Path('probe.xsh').write_text('\n'.join(lines)+'\n')
