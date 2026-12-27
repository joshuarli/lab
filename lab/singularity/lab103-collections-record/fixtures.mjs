import fs from 'node:fs';import {createHash} from 'node:crypto';
const sha=s=>createHash('sha256').update(s).digest('hex');
const library=fs.readFileSync(new URL('shuf-family.xsh',import.meta.url),'utf8');
if(sha(library)!=='3745faf16ab2a2421af3aebe8d5c666712c5b2ac6de5a0a0e6b178e1438ffde7')throw Error('pinned shuf source mismatch');
const fixtures=[],limit=1n<<64n,mask=limit-1n;
const ints=n=>Array.from({length:8},(_,i)=>Number((n>>BigInt(8*(7-i)))&255n));
const lit=xs=>'['+xs.join(', ')+']';
const add=(id,kind,return_type,body,expected=null,metadata={})=>{
 const aggregate=['List[Int]','WideSum'].includes(return_type);
 const source=library+'\n'+body.trim()+'\n'+(aggregate?'print (json.encode(main())?)':'print main()')+'\n';
 fixtures.push({id,kind,source,sha256:sha(source),aggregate,expected,...metadata});
};
const values=[0n,1n,255n,256n,4294967295n,9223372036854775808n,18446744073709551615n,0x0123456789abcdefn,0xfedcba9876543210n];
for(let i=0;i<values.length;i++){
 const a=values[i],x=ints(a);
 add('bitlen-'+i,'success','Int','pure main() -> Int { wide_bit_length('+lit(x)+') }',String(a===0n?0:a.toString(2).length)+'\n',{cli:true,a:a.toString(),oracle_basis:'bigint'});
 for(let j=0;j<values.length;j++){
  const b=values[j],y=ints(b),cli=[[0,0],[8,6],[6,1],[1,6],[7,8]].some(([u,v])=>i===u&&j===v),meta={cli,a:a.toString(),b:b.toString(),oracle_basis:'bigint'};
  add('less-'+i+'-'+j,'success','Bool','pure main() -> Bool { wide_less('+lit(x)+', '+lit(y)+') }',String(a<b)+'\n',meta);
  add('add-'+i+'-'+j,'success','WideSum','pure main() -> WideSum { wide_add('+lit(x)+', '+lit(y)+') }',{value:ints((a+b)&mask),overflow:a+b>=limit},meta);
  add('sub-'+i+'-'+j,'success','List[Int]','pure main() -> List[Int] { wide_subtract('+lit(x)+', '+lit(y)+') }',ints((a-b+limit)&mask),meta);
 }
}
const main=(id,kind,ret,body,expected=null)=>add(id,kind,ret,'pure main() -> '+ret+' {\n'+body+'\n}',expected,{cli:true});
main('alias-index','success','WideSum',`  var a = [1, 2, 3]
  let saved = a
  a[1] = 9
  {value: saved, overflow: a[1] == 9}`,{value:[1,2,3],overflow:true});
main('record-field-alias','success','WideSum',`  let result = wide_add([0, 0, 0, 0, 0, 0, 0, 255], [0, 0, 0, 0, 0, 0, 0, 1])
  var copy = result.value
  copy[0] = 99
  result`,{value:[0,0,0,0,0,0,1,0],overflow:false});
main('append-alias','success','WideSum',`  var a = [1, 2]
  let saved = a
  a += [3, 4]
  {value: saved, overflow: a.len() == 4}`,{value:[1,2],overflow:true});
main('append-order','success','List[Int]',`  var a = [1, -2]
  a += [3, 4]
  a[1] = 6
  a`,[1,6,3,4]);
main('field-projection','success','Bool',`  let sum = wide_add([255, 255, 255, 255, 255, 255, 255, 255], [0, 0, 0, 0, 0, 0, 0, 1])
  sum.overflow`,'true\n');
main('literal-negative-read','success','Int',`  let a = [1, 2, 3]
  a[-1]`,'3\n');
main('literal-negative-zero','success','Int',`  let a = [1, 2, 3]
  a[-0]`,'1\n');
main('computed-negative-read','runtime','Int',`  let a = [1, 2, 3]
  let i = 0 - 1
  a[i]`,'index-out-of-range');
main('literal-negative-write','runtime','Int',`  var a = [1, 2, 3]
  a[-1] = 7
  a[0]`,'index-out-of-range');
main('positive-oob-index','runtime','Int',`  let a = [1, 2, 3]
  a[4]`,'index-out-of-range');
main('negative-oob-named','runtime','Int',`  let a = [1, 2, 3]
  a[-4]`,'index-out-of-range');
main('negative-oob-literal','static-refuse','Int','  [1, 2][-3]');
main('short-shuf-input','runtime','WideSum','  wide_add([1], [2])','index-out-of-range');
const errors=`pure over(x: Int) -> Int { x + 1 }
pure divide(z: Int) -> Int { 7 / z }
`;
add('index-rhs-first','runtime','Int',errors+`pure main() -> Int {
  var a = [1]
  a[over(9223372036854775807)] = divide(0)
  a[0]
}`,null,{cli:true});
add('bounds-rhs-first','runtime','Int',errors+`pure main() -> Int {
  var a = [1]
  a[9] = over(9223372036854775807)
  a[0]
}`,null,{cli:true});
add('index-valid-rhs-overflow','runtime','Int',errors+`pure main() -> Int {
  var a = [1]
  a[0] = over(9223372036854775807)
  a[0]
}`,'integer-overflow',{cli:true});
main('descending-range','success','List[Int]',`  var out = [9]
  for i in range(-3) { out += [i] }
  out`,[9,0,-1,-2]);
main('range-bound-once','success','List[Int]',`  var bound = 3
  var out = [8]
  for i in range(bound) { bound += 1; out += [i] }
  out`,[8,0,1,2]);
main('zero-range','success','List[Int]',`  var out = [8]
  for i in range(0) { out += [i] }
  out`,[8]);
main('wrong-index-type','static-refuse','Int','  [1, 2][true]');
main('wrong-list-element','static-refuse','List[Int]','  [1, false]');
main('wrong-record-field','static-refuse','WideSum','  {value: [1]}');
main('wrong-field-name','static-refuse','Int',`  let sum = wide_add([1, 2, 3, 4, 5, 6, 7, 8], [0, 0, 0, 0, 0, 0, 0, 0])
  sum.unknown`);
main('immutable-index-write','static-refuse','Int',`  let a = [1, 2]
  a[0] = 7
  a[0]`);
main('unsupported-slice','scope-refuse','List[Int]','  [1, 2, 3][1..]');
main('unsupported-record','scope-refuse','Int',`  let data = {other: 3}
  data.other`);
console.log(JSON.stringify(fixtures,null,2));
