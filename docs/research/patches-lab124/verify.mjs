import {analyze,run} from "./inferred.mjs";
import {run as explicit} from "./base.mjs";
import * as old from "./examples.mjs";
import * as wide from "./expanded.mjs";
const normalize=x=>Array.isArray(x)?x.map(normalize):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,normalize(x[k])])):x;
const eq=(a,b)=>JSON.stringify(normalize(a))===JSON.stringify(normalize(b));
const results=[];
function check(name,actual,expected){results.push({name,passed:eq(actual,expected),actual,expected});}
const row=(labels=[],tails=[])=>({labels:[...labels].sort(),tails});
const ok=(value,labels=[],trace=[])=>({ok:true,result:{kind:"success",value},row:row(labels),trace});
const raised=(classification,label,payload,labels=[label],trace=[])=>({ok:true,result:{kind:"outcome",classification,label,payload},row:row(labels),trace});
function positive(name,source,expected,entry="main"){check(name,run(source,entry),expected);}
function shape(n,s,fn,expected){const a=analyze(s);check(n,a.ok?{params:a.signatures[fn].params.map(x=>x.replace(/!.*$/,"!row")),result:a.signatures[fn].result,quantified:a.signatures[fn].quantified}:a,expected);}
function symbolic(n,s,fn,expected){const a=analyze(s);check(n,a.ok?{labels:a.signatures[fn].row.labels,masks:a.signatures[fn].row.tails.map(x=>x.except).sort((x,y)=>JSON.stringify(x).localeCompare(JSON.stringify(y)))}:a,expected);}
const simple=`
fn identity(x){x}
fn apply(f,x){f(x)}
fn choose(flag,x,y){if flag {x} else {y}}
fn pair(f,g,x){f(g(x))}
fn main(){#{a:apply(identity,5),b:apply(identity,"same")}}
`;
shape("principal identity",simple,"identity",{params:["'a"],result:"'a",quantified:["'a"]});
shape("principal apply",simple,"apply",{params:["('a)->'b!row","'a"],result:"'b",quantified:["'a","'b"]});
shape("principal choice",simple,"choose",{params:["Bool","'a","'a"],result:"'a",quantified:["'a"]});
shape("principal composition",simple,"pair",{params:["('a)->'b!row","('c)->'a!row","'c"],result:"'b",quantified:["'a","'b","'c"]});
symbolic("independent composed rows",simple,"pair",{labels:[],masks:[[],[]]});
positive("same scheme polymorphic ordinary calls",simple,ok({a:"5",b:"same"}));
const values=[
 ["Int","1","1"],["Text",'"text"',"text"],["Bool","true",true],["Unit","unit",null],
 ["[Int]","[1,2]",["1","2"]],["{n:Int}","#{n:1}",{n:"1"}]
];
// Independently enumerate all pairs of ordinary type substitutions; equality is oracle.
for(const [ta,la,va] of values)for(const [tb,lb,vb] of values){
 const source="fn id(x){x} fn main(){#{left:id("+la+"),right:id("+lb+")}}";
 positive("ordinary product "+ta+" "+tb,source,ok({left:va,right:vb}));
 const same="fn sameIf(p,x,y){if p {x} else {y}} fn main(){sameIf(true,"+la+","+lb+")}";
 const actual=run(same);
 if(ta===tb)check("ordinary equality "+ta+" "+tb,actual,ok(va));
 else check("ordinary equality "+ta+" "+tb,actual.ok?actual:actual.diagnostic.code,"I_TYPE");
}
const names=["Test.A","Test.B","Test.C"];
const subsets=Array.from({length:8},(_,i)=>names.filter((_,j)=>i&(1<<j)));
const labels="outcome Test.A alt Int;outcome Test.B fail Int;outcome Test.C cancel Int;";
function callback(name,labels){
 return "fn "+name+"(x){"+labels.reduceRight((r,l,i)=>"if x=="+i+" {raise "+l+"(x)} else {"+r+"}","x*1")+"}";
}
const combined=`
fn together(f,g,x){
 let a=f(x); let b=g(x); a*1+b*1
}
fn removeA(f,g,x){handle{together(f,g,x)} with{Test.A(v)=>{v};}}
fn nested(f,g,x){handle{removeA(f,g,x)} with{Test.B(v)=>{v};}}
`;
symbolic("two inferred tails subtract exact names",labels+combined,"nested",{labels:[],masks:[["Test.A","Test.B"],["Test.A","Test.B"]]});
for(let i=0;i<8;i++)for(let j=0;j<8;j++){
 const s=labels+callback("left",subsets[i])+callback("right",subsets[j])+combined+"fn main(){nested(left,right,5)}";
 // Independent finite powerset semantics: membership, then remove two handled labels.
 const expected=names.filter(l=>(subsets[i].includes(l)||subsets[j].includes(l))&&l==="Test.C");
 positive("concrete 3-label substitution "+i+","+j,s,ok("10",expected));
}
const shared=labels+`
fn shared(f,x){
 let a=handle{f(x)} with{Test.A(v)=>{v};};
 let b=handle{f(x)} with{Test.B(v)=>{v};};
 a*1+b*1
}
`;
symbolic("same-tail mask intersection",shared,"shared",{labels:[],masks:[[]]});
for(let i=0;i<8;i++)positive("same-tail union "+i,shared+callback("pick",subsets[i])+"fn main(){shared(pick,5)}",ok("10",subsets[i]));
// Actual reference workload rows, exact result; failure/cancel are separately typed.
function referenceResult(v,labels){
 return v[0]==="ok"?ok(v[1],labels):raised(v[0],v[1],v[2],labels);
}
const scheduleLabels=["Plan.Invalid","Plan.Stopped"],reconcileLabels=["Diff.Conflict"];
for(const [entry,rows] of [["main",wide.jobs],["invalid",wide.invalidJobs],["stopped",wide.stoppedJobs],["none",[]]])
 positive("expanded scheduler "+entry,wide.scheduler,referenceResult(wide.planReference(rows),scheduleLabels),entry);
for(const [entry,rows] of [["main",wide.entries],["conflict",wide.conflicts],["none",[]]])
 positive("expanded reconciliation "+entry,wide.reconciliation,referenceResult(wide.reconcileReference(rows),reconcileLabels),entry);
const cleanup=`
outcome Flow.Fail fail Text;outcome Flow.Other alt Text;outcome Flow.Stop cancel Text;
fn ordered(f,g,x){
 ensure {let called=note("body");f(x)*1+g(x)*1}
   onfail{note("failed")} always {note("always")}
}
fn error(x){raise Flow.Fail("f")}
fn later(x){let logged=note("later");x*1}
fn main(){ordered(error,later,1)}
fn alternative(x){raise Flow.Other("a")}
fn altcase(){ordered(alternative,later,1)}
fn stopped(x){raise Flow.Stop("c")}
fn cancelcase(){ordered(stopped,later,1)}
`;
positive("inferred cleanup fail and strict later operand",cleanup,raised("fail","Flow.Fail","f",["Flow.Fail"],["body","failed","always"]));
positive("inferred alternative cleanup",cleanup,raised("alt","Flow.Other","a",["Flow.Other"],["body","always"]),"altcase");
positive("inferred cancel cleanup",cleanup,raised("cancel","Flow.Stop","c",["Flow.Stop"],["body","always"]),"cancelcase");
const refusals=[
 ["infinite type","fn impossible(f){f(f)}","I_OCCURS"],
 ["ambiguous projection","fn pick(row){row.key}","I_FIELD_AMBIGUOUS"],
 ["ambiguous overload","fn add(x,y){x+y}","I_OVERLOAD_AMBIGUOUS"],
 ["ordinary mismatch","fn id(x){x} fn main(){id(1)*true}","I_TYPE"],
 ["higher order return","fn give(x){fun(y){y}}","I_FIRST_ORDER"],
 ["unresolved payload","outcome E.A fail Int;fn main(){raise E.A(true)}","I_TYPE"],
 ["closed bound rejects row","outcome E.A fail Int;fn f(x){raise E.A(1)} fn g(h:(Int)->Int !{})->Int{h(2)} fn main(){g(f)}","T_CALLBACK_ROW"],
 ["empty row required cleanup","outcome E.A fail Int;fn main(){ensure {1} always{raise E.A(1)}}","T_CLEANUP_ROW"],
 ["escaping generic row","fn apply(f,x){f(x)} fn main(){let value=apply;1}","T_POLYMORPHIC_VALUE"],
 ["undefined function","fn main(){missing(1)}","T_NAME"]
];
for(const [name,s,c] of refusals){const a=analyze(s);check("refuse "+name,a.ok?a:a.diagnostic.code,c);}
// Same old concrete programs must satisfy the new inferred path (old full gate separate).
for(const [s,names] of [[old.scheduler,["main","failing","classifyBad","none"]],
[old.reconciliation,["main","conflict","none"]],
[old.order,["main","cleaned","alternative","canceled","succeed","nested","exactLabel","rethrow"]],
[old.callbacks,["main","zero","other","nested","narrowed"]],[old.payload,["main"]]])
 for(const entry of names)check("v2 parity "+entry,run(s,entry),explicit(s,entry));
const guideExample=`
type Job = {key:Text, revision:Int};
outcome Work.Current alt Job;
outcome Work.Invalid fail Text;
fn choose(j:Job) {
  if j.revision < 0 { raise Work.Invalid(j.key) } else {
    if j.revision == 0 { raise Work.Current(j) } else { j.revision+1 }
  }
}
fn acceptCurrent(f,j) {
  handle { f(j) } with { Work.Current(old) => { old.revision }; }
}
fn main() { acceptCurrent(choose,#{key:"a",revision:0}) }
`;
positive("inferred guide exact example",guideExample,ok("0",["Work.Invalid"]));
const mutationFixtures=[
 ["dropTail",labels+callback("left",["Test.C"])+callback("right",[])+combined+"fn main(){nested(left,right,5)}","main",ok("10",["Test.C"])],
 ["swallowAll",old.order,"exactLabel",raised("fail","Flow.First","2")],
 ["eagerLater",cleanup,"main",raised("fail","Flow.Fail","f",["Flow.Fail"],["body","failed","always"])],
 ["cleanupAlt",cleanup,"altcase",raised("alt","Flow.Other","a",["Flow.Other"],["body","always"])],
 ["cleanupOrder",cleanup,"main",raised("fail","Flow.Fail","f",["Flow.Fail"],["body","failed","always"])]
];
const mutations=mutationFixtures.map(([mode,s,entry,expected])=>{const actual=run(s,entry,mode);return {mode,killed:!eq(actual,expected),actual,expected};});
const passing=results.filter(x=>x.passed).length;
console.log(JSON.stringify({passing,total:results.length,results,mutations},null,2));
if(passing!==results.length||mutations.some(x=>!x.killed))process.exitCode=1;
