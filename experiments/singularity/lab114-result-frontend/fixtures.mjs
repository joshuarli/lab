import fs from 'node:fs';import crypto from 'node:crypto';
const prefix=fs.readFileSync(new URL('tar-family.xsh',import.meta.url),'utf8');
if(crypto.createHash('sha256').update(prefix).digest('hex')!=='e2a0c39db77da1a82cbcdf0e783d2251bf155a4fa8808bf1f77bb7c4b0f41778')throw Error('changed source');
const entry='match main() { Ok(value) => print (json.encode({ok: true, value: value})?); Err(error) => print (json.encode({ok: false, nominal: error is TarError.Invalid, message: error.message})?) }\n';
const fixtures=[];
const limit=9223372036854775807n, min=-limit-1n;
const checked=n=>{if(n>limit||n<min)throw Error('integer-overflow');return n};
const success=n=>'{"ok":true,"value":'+n+'}\n';
const err=message=>JSON.stringify({message,nominal:true,ok:false})+'\n';
const msg='corrupted octal value in tar header';
function oracle(data,s,l){try{let start=BigInt(s),end=checked(start+BigInt(l)),i=start,value=0n;
 const b=idx=>idx<0||idx>=data.length?0:data[Number(idx)];
 while(i<end&&b(i)===32)i=checked(i+1n);
 while(i<end){const digit=b(i);if(digit===0||digit===32)break;if(digit<48||digit>55)return ['success',err(msg)];
 value=checked(checked(checked(value*8n)+BigInt(digit))-48n);i=checked(i+1n);}
 return ['success',success(value)];}catch(e){return ['runtime',e.message]}}
const lit=a=>'b"'+a.map(b=>'\\x'+b.toString(16).padStart(2,'0')).join('')+'"';
const add=(id,kind,body,expected,cli=true,ret='Result[Int]')=>fixtures.push({id,kind,expected,cli,source:prefix+'\n'+body+'\n'+(ret==='Result[Int]'?entry:'print main()\n')});
const main=(id,kind,body,expected,cli=true,ret='Result[Int]')=>add(id,kind,'pure main() -> '+ret+' {\n'+body+'\n}',expected,cli,ret);
const fields=[[],[48],[55],[56],[57],[47],[255],[32],[0],[32,32,48,55,32,56],[48,49,50,51,0,57],[52,32,49],[52,255],[32,0,55],[32,32,32],[49,50,51,52,53,54,55],[48,48,48,48],[55,0,49,32],[50,49,48,0,255],Array(20).fill(55),Array(21).fill(55),[49,...Array(20).fill(55)],Array(22).fill(55)];
for(let j=0;j<fields.length;j++)for(const [i,s,l] of [[0,0,fields[j].length],[1,1,fields[j].length],[2,-1,fields[j].length+1],[3,0,2],[4,fields[j].length,3]]){
 const a=fields[j],[kind,expect]=oracle(a,s,l);main('octal-'+j+'-'+i,kind,'  octal_field('+lit(a)+', '+s+', '+l+')',expect,i===0||j===9||j===19||j===21);}
main('start-upper-overflow','runtime','  octal_field(b"1", 9223372036854775807, 1)','integer-overflow');
main('start-lower-overflow','runtime','  let min = 0 - 9223372036854775807 - 1\n  octal_field(b"1", min, -1)','integer-overflow');
const tandem=(first,second)=>'pure combine(a: Bytes, b: Bytes) -> Result[Int] {\n  let left = octal_field(a, 0, a.len())?\n  let right = octal_field(b, 0, b.len())?\n  Ok(left + right)\n}\npure main() -> Result[Int] { combine('+lit(first)+', '+lit(second)+') }';
add('tandem-valid','success',tandem([49,50],[51]),success(13n));
add('tandem-first-invalid','success',tandem([56],Array(22).fill(55)),err(msg));
add('tandem-second-invalid','success',tandem([49],[56]),err(msg));
add('tandem-real-overflow-first','runtime',tandem(Array(22).fill(55),[56]),'integer-overflow');
const custom='pure failure(n: Int) -> Result[Int] {\n  if n == 0 { return Err(TarError.Invalid("first")) }\n  if n == 1 { return Err(TarError.Invalid("second")) }\n  Ok(n)\n}\npure choose(a: Int, b: Int) -> Result[Int] {\n  let x = failure(a)?\n  let y = failure(b)?\n  Ok(x + y)\n}\n';
for(const [a,b,e] of [[0,1,err('first')],[1,0,err('second')],[2,1,err('second')],[3,2,success(5n)]])add('first-'+a+'-'+b,'success',custom+'pure main() -> Result[Int] { choose('+a+', '+b+') }',e);
main('alias-err','success','  var r = octal_field(b"9", 0, 1)\n  let save = r\n  r = octal_field(b"7", 0, 1)\n  save',err(msg)); 
main('alias-ok','success','  var r = octal_field(b"7", 0, 1)\n  let save = r\n  r = octal_field(b"9", 0, 1)\n  save',success(7n));
main('inspect-err','success','  let r = octal_field(b"9", 0, 1)\n  if r is Err(_) { return Ok(7) }\n  Ok(2)',success(7n));
main('inspect-ok','success','  let r = octal_field(b"1", 0, 1)\n  if r is Ok(_) { return Ok(7) }\n  Ok(2)',success(7n));
main('dead-checked-failure','success','  if false { return octal_field(b"9", 0, 1) }\n  Ok(3)',success(3n));
main('guarded-nested-break','success','  var i = 0\n  var x = 0\n  while i < 3 {\n    var j = 0\n    while j < 5 {\n      break when j == 2\n      x += 1\n      j += 1\n    }\n    i += 1\n  }\n  Ok(x)',success(6n));
main('unicode-message','success','  Err(TarError.Invalid("é 雪"))',err('é 雪'));
main('empty-message','success','  Err(TarError.Invalid(""))',err(''));
main('wrong-ok-payload','static-refuse','  Ok(true)',null);
main('wrong-error-payload','static-refuse','  Err(TarError.Invalid(1))',null);
main('wrong-inspection-type','scope-refuse','  if 1 is Ok(_) { return Ok(1) }\n  Ok(2)',null);
main('propagation-nonresult','scope-refuse','  octal_field(b"1", 0, 1)?',null,true,'Int');
main('unsupported-bare-break','scope-refuse','  var i = 0\n  while i < 5 { i += 1; break }\n  Ok(i)',null);
main('unsupported-pattern','scope-refuse','  let r = octal_field(b"1", 0, 1)\n  if r is Ok(1) { return Ok(1) }\n  Ok(2)',null);
console.log(JSON.stringify(fixtures,null,2));
