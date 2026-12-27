import {run,analyze} from "./inferred-v2.mjs";
import {run as oldRun} from "../patches-lab142/inferred.mjs";
import {source,sizeParts,cases,entry,oracle} from "./fixtures.mjs";
const norm=x=>Array.isArray(x)?x.map(norm):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;
const eq=(a,b)=>JSON.stringify(norm(a))===JSON.stringify(norm(b));
const rows=[];function check(name,actual,expected){rows.push({name,passed:eq(actual,expected),actual,expected});}
const row=labels=>({labels:[...labels].sort(),tails:[]});
const yes=(value,labels=[],trace=[])=>({ok:true,result:{kind:"success",value},row:row(labels),trace});
const raised=(label,payload,labels,trace=[])=>({ok:true,result:{kind:"outcome",label,payload},row:row(labels),trace});
const labels=["Data.Current","Data.Invalid"],extra=[...labels,"Envelope.Malformed"];
let newStoredBytes=0,oldStoredBytes=0;
for(const f of cases)for(const replay of [false,true])for(const arm of ["capture","record"]){
 const actual=(arm==="capture"?run:oldRun)(source[arm]+entry(f.items,replay),"main","normal","core");
 const expected=oracle(f.items,arm,replay);
 const expectedLabels=arm==="capture"?(replay?labels:[]):replay?extra:["Envelope.Malformed"];
 check(f.id+" "+arm+" "+(replay?"replay":"store+inspect"),actual,{ok:true,result:expected.result,row:row(expectedLabels),trace:expected.trace});
 if(!replay&&actual.ok&&actual.result.kind==="success"){
  const n=JSON.stringify(actual.result.value.stored).length;
  if(arm==="capture")newStoredBytes+=n;else oldStoredBytes+=n;
 }
}
// Direct old path stops early; capture collection traverses all before later first transfer.
const direct=source.capture+`
fn main(){map([#{key:"a",current:0,target:-1},#{key:"b",current:0,target:2}],read)}
`;
check("direct nonlocal map short-circuits",run(direct),raised("Data.Invalid",["a","negative"],labels,["visit:a","end:a"]));
// Repeated resumption does not run the saved thunk or its cleanup again.
const repeat=`
outcome E.Now Int;
fn main(){
 let saved=capture(fun(){ensure {let visit=note("visit");raise E.Now(7)} always{note("end")} });
 let a=handle{resume(saved)} with{E.Now(n)=>{let hit=note("first");n};};
 let b=handle{resume(saved)} with{E.Now(n)=>{let hit=note("second");n+1};};
 a*1+b*1
}
`;
check("same saved outcome resumed twice",run(repeat),yes("15",[],["visit","end","first","second"]));
const ordinary=`
fn id(v){v}
fn save(v){capture(fun(){v})}
fn main(){#{a:resume(id(save(5))),b:resume(id(save("text"))),c:save(true)}}
`;
check("ordinary rank1 identity and captured value",run(ordinary),yes({a:"5",b:"text",c:{kind:"captured",result:{kind:"success",value:true}}}));
const s=analyze(ordinary);
check("captured type scheme ordinary generalized",s.ok?{params:s.signatures.save.params,result:s.signatures.save.result,row:s.signatures.save.row,quantified:s.signatures.save.quantified}:s,
 {params:["'a"],result:"Captured['a,!{\"labels\":[],\"tails\":[]}]",
 row:row([]),quantified:["'a"]});
const nested="fn main(){resume(capture(fun(){capture(fun(){42})}))}";
check("nested opaque stored capture",run(nested),yes({kind:"captured",result:{kind:"success",value:"42"}}));
const equality=`
outcome E.A Int;
fn a(n:Int){if n<3 {raise E.A(n)} else {n}}
fn main(){
 let same=capture(fun(){a(1)})==capture(fun(){a(1)});
 let different=capture(fun(){a(1)})!=capture(fun(){a(2)});
 let success=capture(fun(){a(4)})==capture(fun(){a(4)});
 same && different && success
}
`;
check("captured structural equality",run(equality),yes(true));
const narrower=`
outcome E.A Int;outcome E.B Text;
fn collect(f:()->Int !{E.A,E.B}){capture(f)}
fn narrow()->Int{raise E.A(1)}
fn main(){resume(collect(narrow))}
`;
check("concrete declared upper bound retained",run(narrower),raised("E.A","1",["E.A","E.B"]));
const acquire=`
outcome E.A Int;
fn main(){capture(if true {raise E.A(1)} else {fun(){2}})}
`;
check("outer thunk acquisition not captured",run(acquire),raised("E.A","1",["E.A"]));
const malformed=source.record+`fn main(){unpack(#{kind:"forged",value:0,current:#{key:"",current:0,target:0},invalid:empty<Text>})}`;
check("existing record forged discriminator actual checked propagation",oldRun(malformed,"main","normal","core"),raised("Envelope.Malformed","forged",extra));
const refusals=[
 ["forged shape","fn main(){resume(#{kind:\"captured\",result:1})}","T_CAPTURE_TYPE"],
 ["ordinary value","fn main(){resume(1)}","T_CAPTURE_TYPE"],
 ["unknown captured type","fn replay(x:Captured[Int,!{E.A}]){resume(x)}","T_UNKNOWN_LABEL"],
 ["duplicate captured label","outcome E.A Int;fn replay(x:Captured[Int,!{E.A,E.A}]){resume(x)}","T_DUP_ROW"],
 ["unqualified row tail refused","fn replay<r>(x:Captured[Int,!{r}]){resume(x)}","P_LABEL"],
 ["open thunk row","outcome E.A Int;fn store<r>(f:()->Int !{r}){capture(f)}","T_CAPTURE_OPEN_ROW"],
 ["unknown inferred capture parameter","fn replay(x){resume(x)}","T_CAPTURE_TYPE"],
 ["wrong capture arity","fn f(x:Int){x} fn main(){capture(f)}","T_ARITY"],
 ["wrong latent row","outcome E.A Int;outcome E.B Text;fn get(c:Captured[Int,!{E.A}]){resume(c)} fn main(){get(capture(fun()->Int{raise E.B(\"x\")}))}","I_CAPTURE_ROW"],
 ["wrong ordinary captured type","fn get(c:Captured[Int,!{}]){resume(c)} fn main(){get(capture(fun(){true}))}","I_TYPE"],
 ["mixed latent row collection","outcome E.A Int;outcome E.B Int;fn main(){[capture(fun()->Int{raise E.A(1)}),capture(fun()->Int{raise E.B(2)})]}","I_CAPTURE_ROW"],
 ["wrong typed payload","outcome E.A Int;fn main(){capture(fun()->Int{raise E.A(\"x\")})}","I_TYPE"],
 ["absent latent label handler","outcome E.A Int;outcome E.B Int;fn main(){handle{resume(capture(fun()->Int{raise E.A(1)}))} with{E.B(v)=>{v};}}","T_UNUSED_ARM"],
 ["not a thunk","fn main(){capture(2)}","I_CALLBACK"]
];
for(const [name,src,code] of refusals){const a=analyze(src);check("refusal "+name,a.ok?a:a.diagnostic.code,code);}
const guide=`outcome Work.Current Int;
fn choose(n){if n==0 {raise Work.Current(n)} else {n*1}}
fn main(){
  let saved=capture(fun(){choose(0)});
  handle {resume(saved)} with {Work.Current(v)=>{v+1};}
}`;
check("guide exact executable",run(guide),yes("1"));
const f=cases.find(x=>x.id==="triple201");
const first=oracle(f.items,"capture",false);
const expected={ok:true,result:first.result,row:row([]),trace:first.trace};
const replay=oracle(f.items,"capture",true);
const mutants=[
 ["eagerCapture",source.capture+entry(f.items),expected],
 ["captureTwice",source.capture+entry(f.items),expected],
 ["losePayload",source.capture+entry(f.items),expected],
 ["resumeAsData","fn main(){resume(capture(fun(){3}))}",yes("3")],
 ["dropLatent",source.capture+entry(f.items,true),{ok:true,result:replay.result,row:row(labels),trace:replay.trace}]
].map(([mode,src,expected])=>{const actual=run(src,"main",mode,"core");return {mode,killed:!eq(actual,expected),actual,expected};});
let malformedMutation;
try {
 const actual=run(source.capture+entry(f.items),"main","malformedPayload","core");
 malformedMutation={mode:"malformedPayload",killed:false,actual,expected:"TypeError on null payload inspection"};
} catch(e) {
 malformedMutation={mode:"malformedPayload",killed:e instanceof TypeError&&e.message.includes("null"),actual:{name:e.name,message:e.message},expected:"TypeError on null payload inspection"};
}
const passed=rows.filter(r=>r.passed).length,killed=mutants.filter(r=>r.killed).length;
const size=x=>({bytes:x.length,words:x.trim().split(/\s+/).length});
console.log(JSON.stringify({passed,total:rows.length,killed,mutants:mutants.length,sourceSizes:Object.fromEntries(Object.entries({...source,...sizeParts}).map(([k,v])=>[k,size(v)])),storedSerialization:{newStoredBytes,oldStoredBytes},records:rows,mutationResults:mutants,malformedMutation},null,2));
if(passed!==rows.length||killed!==mutants.length||!malformedMutation.killed)process.exitCode=1;
