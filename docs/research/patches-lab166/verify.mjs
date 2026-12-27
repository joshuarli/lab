import {run,analyze} from "./inferred.mjs";
import {rowMetrics} from "./base.mjs";
import {run as closed,analyze as closedAnalyze} from "../patches-lab158/inferred-v2.mjs";
import {run as oldRecord} from "../patches-lab142/inferred.mjs";
import {source as previous,cases as previousCases,entry as previousEntry,oracle as previousOracle} from "../patches-lab158/fixtures.mjs";
const norm=x=>Array.isArray(x)?x.map(norm):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;
const equal=(a,b)=>JSON.stringify(norm(a))===JSON.stringify(norm(b));
const records=[];function check(name,actual,expected){records.push({name,passed:equal(actual,expected),actual,expected});}
const row=labels=>({labels:[...labels].sort(),tails:[]});
const ok=(value,labels=[],trace=[])=>({ok:true,result:{kind:"success",value},row:row(labels),trace});
const raised=(label,payload,labels,trace=[])=>({ok:true,result:{kind:"outcome",label,payload},row:row(labels),trace});
const metrics={count:0,rows:0,normalizations:0,inputTerms:0,peakTerms:0,peakAtoms:0,andPairs:0,subsumptionChecks:0,substitutions:0,guardCalls:0,capRefusals:0,inclusionChecks:0};
function collect(){const m=rowMetrics();metrics.count++;for(const k of Object.keys(metrics))if(k!=="count")metrics[k]=k.startsWith("peak")?Math.max(metrics[k],m[k]):metrics[k]+m[k];}
function measured(source,mode="normal"){const actual=run(source,"main",mode,"core");collect();return actual;}
const names=["Data.A","Data.B","Data.C"],subsets=Array.from({length:8},(_,i)=>names.filter((_,j)=>i&(1<<j)));
const declarations="outcome Data.A Int;outcome Data.B Int;outcome Data.C Int;";
const generic=`
fn gather(f,xs){map(xs,fun(x){capture(fun(){f(x)})})}
fn replay(c){resume(c)}
fn replayAll(xs){map(xs,fun(c){replay(c)})}
`;
function callback(name,labels,type="int"){
 const out=type==="int"?"x*1":'"ordinary"';
 const body=labels.reduceRight((r,l,i)=>"if x=="+i+" {raise "+l+"(x)} else {"+r+"}",out);
 return "fn "+name+"(x){let visit=note(\""+name+"\");"+body+"}";
}
const observed=(labels,x,type="int")=>x<labels.length?{kind:"outcome",label:labels[x],payload:String(x)}:{kind:"success",value:type==="int"?String(x):"ordinary"};
const saved=r=>({kind:"captured",result:r});
const inputs=[0,1,2,9],lit="[0,1,2,9]";
const ordinary=analyze(declarations+generic,"normal","core");collect();
const closedGeneric=closedAnalyze(declarations+generic,"normal","core");
check("closed-only generic capture refusal",closedGeneric.ok?closedGeneric:closedGeneric.diagnostic.code,"T_CAPTURE_OPEN_ROW");
check("generic inferred capture declaration",ordinary.ok?ordinary.signatures.gather.row:ordinary,row([]));
function capturedView(type){
 const marker=",!";return JSON.parse(type.slice(type.lastIndexOf(marker)+marker.length,-1));
}
if(ordinary.ok){
 const sig=ordinary.signatures.gather,callbackRow=JSON.parse(sig.params[0].slice(sig.params[0].indexOf("!")+1)),latent=capturedView(sig.result.slice(1,-1));
 check("same latent row variable inside generic list",latent,callbackRow);
 check("generic replay restores latent row",ordinary.signatures.replay.row,capturedView(ordinary.signatures.replay.params[0]));
}else check("symbolic signatures",ordinary,{ok:true});
for(let i=0;i<8;i++)for(const type of ["int","text"]){
 const R=subsets[i],prefix=declarations+callback("pick",R,type)+generic;
 const results=inputs.map(x=>observed(R,x,type)),trace=inputs.map(()=>"pick");
 check("generic stored "+i+" "+type,measured(prefix+"fn main(){gather(pick,"+lit+")}"),ok(results.map(saved),[],trace));
 const first=results.find(x=>x.kind==="outcome"),wanted={ok:true,result:first??{kind:"success",value:results.map(x=>x.value)},row:row(R),trace};
 check("generic replay "+i+" "+type,measured(prefix+"fn main(){replayAll(gather(pick,"+lit+"))}"),wanted);
}
const higher=generic+`
fn conditional(f,g,x){handle {f(x)} with{Data.A(v)=>{g(x)};}}
fn capBoth(f,g,x){#{held:[capture(fun(){conditional(f,g,x)})]}}
fn restore(box:{held:[Captured[Int,!{Data.A,Data.B,Data.C}]]}){replayAll(box.held)}
`;
const abstract=analyze(declarations+higher,"normal","core");collect();
if(abstract.ok){
 const signature=abstract.signatures.capBoth;
 const latent=capturedView(signature.result.slice(signature.result.indexOf("Captured"),-2));
 check("conditional latent contains conjunction",latent.conditions?.some(c=>c.terms.some(t=>t.length===2)),true);
}else check("conditional captured scheme",abstract,{ok:true});
const handle=(r,l,s)=>names.filter(x=>(x!==l&&r.includes(x))||(r.includes(l)&&s.includes(x)));
for(let i=0;i<8;i++)for(let j=0;j<8;j++){
 const R=subsets[i],S=subsets[j],expected=handle(R,"Data.A",S),prefix=declarations+callback("first",R)+callback("second",S)+higher;
 const first=observed(R,0),second=first.kind==="outcome"&&first.label==="Data.A"?observed(S,0):first;
 const trace=first.kind==="outcome"&&first.label==="Data.A"?["first","second"]:["first"];
 check("conditional latent raw "+i+","+j,measured(prefix+"fn main(){capBoth(first,second,0)}"),ok({held:[saved(second)]},[],trace));
 const desired={ok:true,result:second.kind==="success"?{kind:"success",value:[second.value]}:second,row:row(expected),trace};
 check("conditional latent resume "+i+","+j,measured(prefix+"fn main(){let box=capBoth(first,second,0);replayAll(box.held)}"),desired);
 // Each independent closed pair joins on explicit list, branch, append; no payload conversion.
 const p=declarations+callback("first",R)+callback("second",S)+generic;
 const union=[...new Set([...R,...S])].sort(),trace2=["first","second"];
 check("list least union "+i+","+j,measured(p+"fn main(){replayAll([capture(fun(){first(5)}),capture(fun(){second(5)})])}"),ok(["5","5"],union,trace2));
 check("branch least union "+i+","+j,measured(p+"fn main(){replay(if true {capture(fun(){first(5)})} else {capture(fun(){second(5)})})}"),ok("5",union,["first"]));
 check("append least union "+i+","+j,measured(p+"fn main(){let before=[capture(fun(){first(5)})];replayAll(append(before,capture(fun(){second(5)})))}"),ok(["5","5"],union,trace2));
 const bound=declarations+callback("first",R)+"fn bounded(c:Captured[Int,!{"+S.join(",")+"}]){resume(c)} fn main(){bounded(capture(fun(){first(5)}))}";
 const actual=measured(bound);
 if(R.every(x=>S.includes(x)))check("annotated wider bound "+i+","+j,actual,ok("5",S,["first"]));
 else check("annotated unsafe narrowing "+i+","+j,actual.ok?actual:actual.diagnostic.code,"T_CAPTURE_NARROW");
 const same=declarations+callback("first",R)+callback("second",S)+`
 fn combining<r>(a:Captured[Int,!{r}],b:Captured[Int,!{r}]){resume(a)*1+resume(b)*1}
 fn main(){combining(capture(fun(){first(5)}),capture(fun(){second(5)}))}
 `;
 check("shared latent bound "+i+","+j,measured(same),ok("10",union,trace2));
}
// Nested immutable record/list joins and no mutation of original collection.
const shape=declarations+generic+callback("first",["Data.A"])+callback("second",["Data.B"])+`
fn main(){
 let a=#{kept:[capture(fun(){first(5)})]};
 let b=#{kept:[capture(fun(){second(5)})]};
 let both=if false {a} else {b};
 #{before:replayAll(a.kept),after:replayAll(both.kept)}
}
`;
check("nested immutable join",measured(shape),ok({before:["5"],after:["5"]},["Data.A","Data.B"],["first","second"]));
const payload=`
outcome Outer.Inner Int;
outcome Outer.Box Captured[Int,!{Outer.Inner}];
fn make()->Int{raise Outer.Box(capture(fun()->Int{raise Outer.Inner(9)}))}
fn main(){handle{make()} with{Outer.Box(c)=>{resume(c)};}}
`;
check("captured typed payload exact nested retransfer",measured(payload),raised("Outer.Inner","9",["Outer.Inner"]));
const negatives=[
 ["unsafe narrow",declarations+"fn take(c:Captured[Int,!{Data.A}]){resume(c)} fn main(){take(capture(fun()->Int{raise Data.B(2)}))}","T_CAPTURE_NARROW"],
 ["mixed ordinary success",declarations+"fn main(){[capture(fun(){1}),capture(fun(){true})]}","I_TYPE"],
 ["unknown existential input",declarations+"fn leak<r>()->Captured[Int,!{r}]{capture(fun(){1})}","T_ROW_UNBOUND"],
 ["escaped row-polymorphic function",declarations+generic+"fn main(){let f=gather;1}","T_POLYMORPHIC_VALUE"],
 ["unknown successful type",declarations+"fn main(){capture(fun(){raise Data.A(1)})}","I_AMBIGUOUS_ENTRY"],
 ["forged captured record",declarations+"fn main(){resume(#{kind:\"captured\",result:1})}","T_CAPTURE_TYPE"],
 ["mixed captured annotation row",declarations+"fn f<r>(x:Captured[Int,!{r,Data.A}]){resume(x)}","T_CAPTURE_ROW_SHAPE"],
 ["unbound captured annotation",declarations+"fn f(x:Captured[Int,!{r}]){resume(x)}","T_CAPTURE_ROW_VAR"],
 ["open narrowing absent proof",declarations+"fn bound(c:Captured[Int,!{Data.A}]){resume(c)} fn forward<r>(c:Captured[Int,!{r}]){bound(c)}","T_CAPTURE_NARROW"],
 ["wrong typed payload",declarations+"fn main(){capture(fun()->Int{raise Data.A(true)})}","I_TYPE"]
];
for(const [name,src,code] of negatives){const a=name==="unknown successful type"?measured(src):analyze(src,"normal","core");check("refuse "+name,a.ok?a:a.diagnostic.code,code);}
// Actual DNF construction inside latent capture type, and composition causing
// a bounded symbolic latent type substitution to overflow instead of publishing.
function capBody(depth,width,start=0){
 const groups=Array.from({length:depth},(_,i)=>Array.from({length:width},(_,j)=>"f"+(i+start)+"_"+j));
 let body="raise Data.C(7)";
 for(let i=depth-1;i>=0;i--)body="handle {"+groups[i].map(n=>n+"(x)*1").join("+")+"} with {Data.A(v"+i+")=>{"+body+"};}";
 return {groups,body};
}
const b=capBody(7,2);
const cap=declarations+"fn blow("+b.groups.flat().concat("x").join(",")+"){capture(fun(){"+b.body+"})}";
const more=capBody(5,2,1);
const capSub=declarations+`
fn captureGuard(f,g,x){capture(fun(){handle {f(x)} with {Data.A(v)=>{g(x)};}})}
`+"fn blow(f0_0,f0_1,"+more.groups.flat().join(",")+",x){captureGuard(fun(n){f0_0(n)*1+f0_1(n)*1},fun(n){let x0=n;"+more.body.replaceAll("(x)","(x0)")+"},x)}";
const caps=[];
for(const [name,s] of [["latent construction",cap],["latent substitution",capSub]]){
 const a=analyze(s,"normal","core");caps.push({name,actual:a,metrics:rowMetrics()});
 check("bounded fail closed "+name,a.ok?a:a.diagnostic.code,"I_ROW_COMPLEXITY");
}
// Prior closed-capture fixture behavior on new candidate vs V5/record arm.
for(const f of previousCases)for(const replay of [false,true]){
 const src=previous.capture+previousEntry(f.items,replay);
 check("V5 parity "+f.id+" "+replay,measured(src),closed(src,"main","normal","core"));
}
const closedMixed=closedAnalyze(declarations+"fn main(){[capture(fun()->Int{raise Data.A(1)}),capture(fun()->Int{raise Data.B(2)})]}","normal","core");
check("V5 heterogeneous closed collection refusal",closedMixed.ok?closedMixed:closedMixed.diagnostic.code,"I_CAPTURE_ROW");
let recordBytes=0,capturedBytes=0;
for(const f of previousCases){
 const r=oldRecord(previous.record+previousEntry(f.items,false),"main","normal","core"),want=previousOracle(f.items,"record",false);
 check("record envelope actual "+f.id,r,{ok:true,result:want.result,row:row(["Envelope.Malformed"]),trace:want.trace});
 const c=measured(previous.capture+previousEntry(f.items,false));
 if(r.ok&&c.ok){recordBytes+=JSON.stringify(r.result.value.stored).length;capturedBytes+=JSON.stringify(c.result.value.stored).length;}
}
const mutations=[
 ["dropCaptureSubstitution",declarations+callback("pick",["Data.A"])+generic+"fn main(){replayAll(gather(pick,[0,1]))}",raised("Data.A","0",["Data.A"],["pick","pick"])],
 ["dropJoin",declarations+generic+callback("first",["Data.A"])+callback("second",["Data.B"])+"fn main(){replayAll([capture(fun(){first(5)}),capture(fun(){second(5)})])}",ok(["5","5"],["Data.A","Data.B"],["first","second"])],
 ["unsafeNarrow",negatives[0][1],{ok:false,diagnostic:{code:"T_CAPTURE_NARROW"}}],
 ["dropLatent",declarations+generic+callback("pick",["Data.B"])+"fn main(){replayAll(gather(pick,[0,5]))}",raised("Data.B","0",["Data.B"],["pick","pick"])]
].map(([mode,s,expected])=>{
 const actual=run(s,"main",mode,"core");
 return {mode,killed:mode==="unsafeNarrow"?actual.ok:!equal(actual,expected),actual,expected};
});
const guide=`outcome Work.Current Int;
fn choose(n){if n==0 {raise Work.Current(n)} else {n*1}}
fn collect(f,xs){map(xs,fun(x){capture(fun(){f(x)})})}
fn replay(c){resume(c)}
fn main(){
 let values=collect(choose,[0,2]);
 map(values,fun(c){handle {replay(c)} with {Work.Current(v)=>{v+1};}})
}`;
check("guide exact executable",measured(guide),ok(["1","2"]));
const passed=records.filter(r=>r.passed).length,killed=mutations.filter(r=>r.killed).length;
console.log(JSON.stringify({passed,total:records.length,killed,mutants:mutations.length,metrics,caps,baselineStoredBytes:{recordBytes,capturedBytes},symbolic:ordinary,conditional:abstract,records,mutationResults:mutations},null,2));
if(passed!==records.length||killed!==mutations.length)process.exitCode=1;
