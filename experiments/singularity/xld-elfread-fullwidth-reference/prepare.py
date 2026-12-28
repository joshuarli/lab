from pathlib import Path
import json
p=Path('.')
# Existing owner helper unchanged, preserved verbatim in generated fixture.
x=(p/'frozen/kernels.xsh').read_text()
helper=x[x.index('pure u64('):x.index('pure elfread(')]
assert helper.endswith('\n\n')
cases=[
 ('empty',[],0),('short',[1,2,3,4,5,6,7],0),
 ('zero',[0]*8,0),('ff',[255]*8,0),
 ('highbit',[0]*7+[128],0),('max',[255]*7+[127],0),
 ('lowbit',[1]+[0]*7,0),('endian',[1,2,3,4,5,6,7,8],0),
 ('endian-reversed',[8,7,6,5,4,3,2,1],0),
 ('negative',[1,2,3,4,5,6,7,8],-1),
 ('min',[1,2,3,4,5,6,7,8],-(1<<63)),('max-offset',[1,2,3,4,5,6,7,8],(1<<63)-1),
 ('len',[1,2,3,4,5,6,7,8],8),
 ('beyond',[1,2,3,4,5,6,7,8],9),
 ('one-short',[1,2,3,4,5,6,7,8],1),
 ('unaligned',[17,1,2,3,4,5,6,7,8,19],1),
 ('last-valid',[17,19,1,2,3,4,5,6,7,8],2),
 ('last-too-late',[17,19,1,2,3,4,5,6,7,8],3),
 ('sentinel-valid',[11]+[255]*8+[22],1),
 ('sentinel-invalid',[11]+[255]*8+[22],3),
]
(p/'CASES.json').write_text(json.dumps(cases,indent=2)+'\n')
xi=lambda a:'(-9223372036854775807 - 1)' if a==-(1<<63) else str(a)
lines=[helper, 'proc main() {','  let seed = args[0] as Int']
for name,data,at in cases:
 b='b""' if not data else 'bytes.from_ints(['+', '.join(map(str,data))+']) ?? b""'
 # Explicit local binding avoids contextual list shape and ensures same actual bytes.
 lines += [f'  let data_{name.replace("-","_")} = {b}',f'  print f"{name} {{u64(data_{name.replace("-","_")}, {xi(at)})}}"']
lines += ['  let varying = bytes.from_ints([(i * 37 + seed * 11) % 256 for i in range(23)]) ?? b""',
          '  for at in range(-1, 25) { print f"vary-{at} {u64(varying, at)}" }','}','main()']
(p/'fullwidth.xsh').write_text('\n'.join(lines)+'\n')
# Equivalent checked i64-offset comparator, no unchecked casts or indexing.
r='''fn u64_at_checked(data: &[u8], at: i64) -> i64 {
    let Ok(offset) = usize::try_from(at) else { return -1; };
    let Some(end) = offset.checked_add(8) else { return -1; };
    let Some(slice) = data.get(offset..end) else { return -1; };
    let Ok(raw): Result<[u8; 8], _> = slice.try_into() else { return -1; };
    i64::from_le_bytes(raw)
}

fn main() {
    let seed: i64 = std::env::args().nth(1).unwrap().parse().unwrap();
'''
for name,data,at in cases:
 r+=f'    println!("{name} {{}}", u64_at_checked(&{data!r}, {at}i64));\n'
r+='''    let varying: Vec<u8> = (0..23).map(|i| u8::try_from((i * 37 + seed * 11) % 256).unwrap()).collect();
    for at in -1..25 {
        println!("vary-{at} {}", u64_at_checked(&varying, at));
    }
}
'''
(p/'fullwidth.rs').write_text(r)
# Independent arithmetic reference: direct little-endian weighted sum then signed mapping,
# checking mathematically valid offsets. No product helper or compiled result.
def read(data,at):
 if at<0 or at+8>len(data):return -1
 v=sum(data[at+j]<<(8*j) for j in range(8))
 return v-(1<<64) if v>=1<<63 else v
for seed in (1,19):
 rows=[(name,read(data,at)) for name,data,at in cases]
 data=[(i*37+seed*11)%256 for i in range(23)]
 rows += [(f'vary-{at}',read(data,at)) for at in range(-1,25)]
 (p/f'EXPECTED-{seed}.txt').write_text(''.join(f'{name} {v}\n' for name,v in rows))
