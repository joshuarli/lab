// Exact pinned real wc helper family, appended independently authored entry adapters only.
import fs from 'node:fs';import {createHash} from 'node:crypto';
const sha=s=>createHash('sha256').update(s).digest('hex');
const library=fs.readFileSync(new URL('wc-family.xsh',import.meta.url),'utf8');
if(sha(library)!=='29d0697aeec1175ab146cdb5e024328812e98ff8eb55ddad50e3d18d186b50fd')throw Error('pinned function bytes mismatch');
const fixtures=[];
const lit=bytes=>'b"'+bytes.map(b=>'\\x'+b.toString(16).padStart(2,'0')).join('')+'"';
const decoder=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true});
function width(bytes,at){
 if(at<0||at>=bytes.length)return 1; // actual wc absent lead fallback, not UTF validity
 for(let n=1;n<=4&&at+n<=bytes.length;n++){try{if([...decoder.decode(Uint8Array.from(bytes.slice(at,at+n)))].length===1)return n;}catch{}}
 return 0;
}
const add=(id,kind,body,expect=null,metadata={})=>{const source=library+'\n'+body.trim()+'\nprint main()\n';fixtures.push({id,kind,source,sha256:sha(source),expected:expect,...metadata});};
const w=(id,bytes,at,cli=true)=>add(id,'success','pure main() -> Int { sequence_width('+lit(bytes)+', '+at+') }',String(width(bytes,at))+'\n',{bytes,at,cli,oracle_basis:at>=0&&at<bytes.length?'independent-fatal-decoder':'actual-absent-lead-contract'});
for(let b=0;b<256;b++)w('lead-'+b,[b],0,[0,127,128,255].includes(b));
const multibyte=[
 ['two-low',[0xc2,0x80]],['two-high',[0xdf,0xbf]],['two-bad-low',[0xc2,0x7f]],['two-bad-high',[0xdf,0xc0]],
 ['three-e0-low',[0xe0,0xa0,0x80]],['three-e0-overlong',[0xe0,0x9f,0xbf]],['three-e0-max',[0xe0,0xbf,0xbf]],
 ['three-e1',[0xe1,0x80,0x80]],['three-ec',[0xec,0xbf,0xbf]],['three-ed-low',[0xed,0x80,0x80]],['three-ed-max',[0xed,0x9f,0xbf]],['three-ed-surrogate',[0xed,0xa0,0x80]],
 ['three-ee',[0xee,0xbf,0xbf]],['three-ef',[0xef,0xbf,0xbf]],['three-bom',[0xef,0xbb,0xbf]],['three-bad-third',[0xe2,0x82,0x41]],['three-truncated',[0xe2,0x82]],
 ['four-f0-low',[0xf0,0x90,0x80,0x80]],['four-f0-overlong',[0xf0,0x8f,0xbf,0xbf]],['four-f1',[0xf1,0x80,0x80,0x80]],['four-f3',[0xf3,0xbf,0xbf,0xbf]],
 ['four-f4-max',[0xf4,0x8f,0xbf,0xbf]],['four-f4-too-high',[0xf4,0x90,0x80,0x80]],['four-f5',[0xf5,0x80,0x80,0x80]],['four-bad-fourth',[0xf0,0x90,0x80,0x7f]],['four-truncated',[0xf0,0x90,0x80]],['four-emoji',[0xf0,0x9f,0x98,0x80]],
 ['overlong-two',[0xc0,0x80]],['overlong-two-2',[0xc1,0xbf]],['raw-nul',[0,255]],['raw-invalid',[255,0,128]]
];
for(const [id,bytes] of multibyte)w(id,bytes,0);
const offsets=[['offset-two',[65,0xc2,0xa2],1],['offset-four',[0,0xf0,0x9f,0x98,0x80],1],['offset-continuation',[0xc2,0xa2],1],['offset-negative',[65],-1],['offset-end',[65],1],['offset-far',[255],5],['offset-empty',[],0]];
for(const [id,bytes,at] of offsets)w(id,bytes,at);
for(const [id,b,at] of [['continuation-low',128,0],['continuation-high',191,0],['continuation-below',127,0],['continuation-above',192,0],['continuation-absent',128,1]])add(id,'success','pure main() -> Bool { continuation('+lit([b])+', '+at+') }',String(at===0&&b>=128&&b<192)+'\n',{cli:true,bytes:[b],at});
for(const [id,b,at,lo,hi] of [['range-min',160,0,160,191],['range-max',191,0,160,191],['range-out',159,0,160,191],['range-absent-zero',42,1,0,0],['range-absent-nonzero',42,1,1,255]]){const value=at===0?b:0;add(id,'success','pure main() -> Bool { byte_in_range('+lit([b])+', '+at+', '+lo+', '+hi+') }',String(value>=lo&&value<=hi)+'\n',{cli:true,bytes:[b],at,lo,hi});}
const stream=[0,65,0xc2,0xa2,0xe0,0xa0,0x80,255,0xf0,0x9f,0x98,0x80,0xe2,0x82];
let count=0;for(let at=0;at<stream.length;){const n=width(stream,at);if(n===0)at++;else{at+=n;count++;}}
add('whole-scan','success',`pure scan(data: Bytes) -> Int {
  var at = 0
  var count = 0
  while at < data.len() {
    let size = sequence_width(data, at)
    if size == 0 { at += 1 } else { at += size; count += 1 }
  }
  count
}
pure main() -> Int { scan(${lit(stream)}) }`,String(count)+'\n',{cli:true,bytes:stream,oracle_basis:'independent-fatal-decoder'});
add('alias-rebind','success',`pure main() -> Int {
  var data = b"\\xc2\\xa2"
  let saved = data
  data = b"\\xff"
  sequence_width(saved, 0) * 10 + sequence_width(data, 0)
}`,'20\n',{cli:true});
add('present-zero-lazy','success',`pure over(x: Int) -> Int { x + 1 }
pure main() -> Int { b"\\x00".byte_at(0) ?? over(9223372036854775807) }`,'0\n',{cli:true});
add('absent-lazy-overflow','runtime',`pure over(x: Int) -> Int { x + 1 }
pure main() -> Int { b"".byte_at(0) ?? over(9223372036854775807) }`,'integer-overflow',{cli:true});
add('negative-index-fallback','success',`pure main() -> Int { b"\\xff".byte_at(-1) ?? 7 }`,'7\n',{cli:true});
add('end-index-fallback','success',`pure main() -> Int { b"\\xff".byte_at(1) ?? 9 }`,'9\n',{cli:true});
add('byte-last','success',`pure main() -> Int { b"\\x00\\xff".byte_at(1) ?? 7 }`,'255\n',{cli:true});
add('byte-len','success',`pure main() -> Int { b"\\x00\\xff\\xe2".len() }`,'3\n',{cli:true});
add('offset-overflow-dead','success',`pure main() -> Int { sequence_width(b"", 9223372036854775807) }`,'1\n',{cli:true});
add('wrong-byte-index','static-refuse',`pure main() -> Int { b"a".byte_at(true) ?? 0 }`,null,{cli:true});
add('wrong-receiver','static-refuse',`pure main() -> Int { (3).byte_at(0) ?? 0 }`,null,{cli:true});
add('wrong-byte-arity','static-refuse',`pure main() -> Int { b"a".byte_at() ?? 0 }`,null,{cli:true});
add('wrong-fallback','static-refuse',`pure main() -> Int { b"a".byte_at(0) ?? false }`,null,{cli:true});
add('wrong-bytes-arg','static-refuse',`pure main() -> Int { sequence_width(12, 0) }`,null,{cli:true});
add('malformed-byte','static-refuse',`pure main() -> Int { b"\\xGG".len() }`,null,{cli:true});
add('unsupported-bytes-slice','scope-refuse',`pure main() -> Int { b"abc"[0..2].len() }`,null,{cli:true});
console.log(JSON.stringify(fixtures,null,2));
