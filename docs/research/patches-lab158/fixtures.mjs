const types=`
type Item={key:Text,current:Int,target:Int};
outcome Data.Current Item;
outcome Data.Invalid [Text];
`;
const read=`
fn read(j:Item){
 ensure {
  let visit=note("visit:"+j.key);
  if j.target<0 {raise Data.Invalid([j.key,"negative"])} else {
   if j.current==j.target {raise Data.Current(j)} else {j.target+1}
  }
 } always {note("end:"+j.key)}
}
fn id(v){v}
`;
const capturePart=`
type Saved=Captured[Int,!{Data.Current,Data.Invalid}];
type Box={saved:[Saved]};
fn collect(f:(Item)->Int !{Data.Current,Data.Invalid},items:[Item]){
 #{saved:map(items,fun(j:Item){capture(fun(){f(j)})})}
}
fn inspect(c:Saved){
 handle {
  let v=resume(c);
  #{kind:"ok",value:v,key:"",errors:empty<Text>}
 } with {
  Data.Current(p)=>{#{kind:"current",value:p.current,key:p.key,errors:empty<Text>}};
  Data.Invalid(ps)=>{#{kind:"invalid",value:0,key:"",errors:ps}};
 }
}
fn inspectBox(b:Box){map(b.saved,inspect)}
fn replayBox(b:Box){map(b.saved,fun(c:Saved){resume(c)})}
fn reportBoth(b:Box){#{stored:b.saved,inspected:inspectBox(b)}}
`;
const recordPart=`
outcome Envelope.Malformed Text;
type Saved={kind:Text,value:Int,current:Item,invalid:[Text]};
type Box={saved:[Saved]};
fn pack(f:(Item)->Int !{Data.Current,Data.Invalid},j:Item){
 let emptyItem=#{key:"",current:0,target:0};
 handle {
  let v=f(j);
  #{kind:"ok",value:v,current:emptyItem,invalid:empty<Text>}
 } with {
  Data.Current(p)=>{#{kind:"current",value:0,current:p,invalid:empty<Text>}};
  Data.Invalid(ps)=>{#{kind:"invalid",value:0,current:emptyItem,invalid:ps}};
 }
}
fn collect(f:(Item)->Int !{Data.Current,Data.Invalid},items:[Item]){
 #{saved:map(items,fun(j:Item){pack(f,j)})}
}
fn unpack(c:Saved){
 if c.kind=="ok" {c.value} else {
  if c.kind=="current" {raise Data.Current(c.current)} else {
   if c.kind=="invalid" {raise Data.Invalid(c.invalid)} else {raise Envelope.Malformed(c.kind)}
  }
 }
}
fn inspect(c:Saved){
 handle {
  let v=unpack(c);
  #{kind:"ok",value:v,key:"",errors:empty<Text>}
 } with {
  Data.Current(p)=>{#{kind:"current",value:p.current,key:p.key,errors:empty<Text>}};
  Data.Invalid(ps)=>{#{kind:"invalid",value:0,key:"",errors:ps}};
 }
}
fn inspectBox(b:Box){map(b.saved,inspect)}
fn replayBox(b:Box){map(b.saved,fun(c:Saved){unpack(c)})}
fn reportBoth(b:Box){#{stored:b.saved,inspected:inspectBox(b)}}
`;
export const source={capture:types+read+capturePart,record:types+read+recordPart};
export const sizeParts={types,read,capturePart,recordPart};
export const cases=[];
const variants=["ok","current","invalid"];
function item(key,kind){return kind==="ok"?{key,current:0,target:2}:kind==="current"?{key,current:3,target:3}:{key,current:7,target:-1};}
for(let i=0;i<3;i++)for(let j=0;j<3;j++)for(let k=0;k<3;k++){
 cases.push({id:"triple"+i+j+k,items:[item("a",variants[i]),item("b",variants[j]),item("c",variants[k])]});
}
cases.push({id:"empty",items:[]});
for(const kind of variants)cases.push({id:"single-"+kind,items:[item("one",kind)]});
cases.push({id:"larger",items:Array.from({length:12},(_,i)=>item("j"+i,variants[i%3]))});
const literal=x=>typeof x==="string"?JSON.stringify(x):typeof x==="number"?String(x):
 "#{"+Object.entries(x).map(([k,v])=>k+":"+literal(v)).join(",")+"}";
export function entry(items,replay=false){
 const input=items.length?"["+items.map(literal).join(",")+"]":"empty<Item>";
 return "fn main(){let b=id(collect(read,"+input+"));"+(replay?"replayBox(b)":"reportBoth(b)")+"}";
}
// Only this external reference knows the literal test inputs; no candidate helpers.
const itemWire=j=>({key:j.key,current:String(j.current),target:String(j.target)});
function one(j){
 if(j.target<0)return {kind:"outcome",label:"Data.Invalid",payload:[j.key,"negative"]};
 if(j.current===j.target)return {kind:"outcome",label:"Data.Current",payload:itemWire(j)};
 return {kind:"success",value:String(j.target+1)};
}
export function oracle(items,arm,replay){
 const captured=items.map(one),trace=items.flatMap(j=>["visit:"+j.key,"end:"+j.key]);
 if(replay){const first=captured.find(x=>x.kind==="outcome");return {result:first??{kind:"success",value:captured.map(x=>x.value)},trace};}
 const dummy={key:"",current:"0",target:"0"};
 const stored=arm==="capture"?captured.map(result=>({kind:"captured",result})):captured.map(r=>
  r.kind==="success"?{kind:"ok",value:r.value,current:dummy,invalid:[]}:
  r.label==="Data.Current"?{kind:"current",value:"0",current:r.payload,invalid:[]}:
  {kind:"invalid",value:"0",current:dummy,invalid:r.payload});
 const inspected=captured.map(r=>r.kind==="success"?{kind:"ok",value:r.value,key:"",errors:[]}:
  r.label==="Data.Current"?{kind:"current",value:r.payload.current,key:r.payload.key,errors:[]}:
  {kind:"invalid",value:"0",key:"",errors:r.payload});
 return {result:{kind:"success",value:{stored,inspected}},trace};
}
