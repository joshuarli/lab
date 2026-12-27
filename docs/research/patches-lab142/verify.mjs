import {run,analyze} from "./inferred.mjs";
import {rowMetrics} from "./base.mjs";
import {run as oldRun,analyze as oldAnalyze} from "../patches-lab134/inferred.mjs";
import {labels3,subsets,finiteSource,scopeSources} from "../patches-lab134/scope-fixtures.mjs";
import * as wide from "../patches-lab134/expanded.mjs";
const norm=x=>Array.isArray(x)?x.map(norm):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;
const eq=(a,b)=>JSON.stringify(norm(a))===JSON.stringify(norm(b));
const results=[];
function check(name,actual,expected){results.push({name,passed:eq(actual,expected),actual,expected});}
const row=labels=>({labels:[...labels].sort(),tails:[]});
const ok=(value,labels,trace=[])=>({ok:true,result:{kind:"success",value},row:row(labels),trace});
const raised=(label,payload,labels,trace=[])=>({ok:true,result:{kind:"outcome",label,payload},row:row(labels),trace});
const metrics={count:0,rows:0,normalizations:0,inputTerms:0,peakTerms:0,peakAtoms:0,andPairs:0,subsumptionChecks:0,substitutions:0,guardCalls:0,capRefusals:0};
function collect(){
 const m=rowMetrics();metrics.count++;
 for(const k of Object.keys(metrics))if(k!=="count")metrics[k]=k.startsWith("peak")?Math.max(metrics[k],m[k]):metrics[k]+m[k];
}
function measured(s,entry="main",mode="normal"){const r=run(s,entry,mode,"core");collect();return r;}
let previousBroad=0,newExact=0;
for(let i=0;i<8;i++)for(let j=0;j<8;j++){
 const selection=subsets[i],possible=subsets[j];
 for(let n=0;n<=possible.length;n++){
  const label=possible[n],trace=label&&selection.includes(label)?["selected","always"]:["always"];
  const expected=label?raised(label,String(n),possible,trace):ok(String(n),possible,trace);
  const source=finiteSource("core",selection,possible,n),old=oldRun(source,"main","normal","core");
  if(!eq(old,expected))previousBroad++;
  const actual=measured(source);
  if(eq(actual,expected))newExact++;
  check("conditional H same-label "+i+","+j+","+n,actual,expected);
 }
}
check("same-label exact conditional aggregate",{newExact,previousBroad},{newExact:160,previousBroad:79});
const declarations="outcome Flow.A Int;outcome Flow.B Int;outcome Flow.C Int;";
const higher=`
fn guarded(f,g,x){handle {f(x)} with{Flow.A(v)=>{g(x)};}}
fn nested(f,g,h,x){handle {guarded(f,g,x)} with{Flow.B(v)=>{h(x)};}}
`;
function callback(name,labels){
 return "fn "+name+"(x){"+labels.reduceRight((r,l,i)=>"if x=="+i+" {raise "+l+"(x)} else {"+r+"}","x*1")+"}";
}
// Independent concrete set semantics: first remove handled label; only include
// the arm's possible row if the actual substituted body row can contain that label.
function abstractHandle(body,label,arm){
 return labels3.filter(l=>(l!==label&&body.includes(l))||(body.includes(label)&&arm.includes(l)));
}
function actualCallback(labels,x){return x<labels.length?{kind:"outcome",label:labels[x],payload:String(x)}:{kind:"success",value:String(x)};}
function actualHandle(result,label,arm,x){return result.kind==="outcome"&&result.label===label?actualCallback(arm,x):result;}
const symbolic=analyze(declarations+higher,"normal","core");collect();
function abstractRows(s,fn,sets){
 if(!s.ok)return s;
 const sig=s.signatures[fn],assignment=new Map();
 sig.params.slice(0,sets.length).forEach((p,i)=>{
  const v=JSON.parse(p.slice(p.indexOf("!")+1)).tails[0].variable;assignment.set(v,sets[i]);
 });
 const row=sig.row;
 return labels3.filter(l=>row.labels.includes(l)||
   row.tails.some(t=>!t.except.includes(l)&&assignment.get(t.variable)?.includes(l))||
   row.conditions?.some(c=>c.label===l&&c.terms.some(term=>term.every(a=>assignment.get(a.variable)?.includes(a.label)))));
}
let guardedBroad=0,nestedBroad=0;
for(let i=0;i<8;i++)for(let j=0;j<8;j++){
 const R=subsets[i],S=subsets[j],expected=abstractHandle(R,"Flow.A",S);
 check("guarded symbolic "+i+","+j,abstractRows(symbolic,"guarded",[R,S]),expected);
 const prefix=declarations+callback("f0",R)+callback("f1",S)+higher;
 for(const x of [0,5]){
  const source=prefix+"fn main(){guarded(f0,f1,"+x+")}";
  const result=actualHandle(actualCallback(R,x),"Flow.A",S,x);
  const want={ok:true,result,row:row(expected),trace:[]};
  const previous=oldRun(source,"main","normal","core");
  if(!eq(previous,want))guardedBroad++;
  check("guarded concrete "+i+","+j+","+x,measured(source),want);
 }
}
for(let i=0;i<8;i++)for(let j=0;j<8;j++)for(let k=0;k<8;k++){
 const R=subsets[i],S=subsets[j],T=subsets[k],mid=abstractHandle(R,"Flow.A",S),expected=abstractHandle(mid,"Flow.B",T);
 check("nested symbolic "+i+","+j+","+k,abstractRows(symbolic,"nested",[R,S,T]),expected);
 // Two concrete executions per exact assignment, including actual selected-arm and success cases.
 const prefix=declarations+callback("f0",R)+callback("f1",S)+callback("f2",T)+higher;
 for(const x of [0,5]){
  const source=prefix+"fn main(){nested(f0,f1,f2,"+x+")}";
  const result=actualHandle(actualHandle(actualCallback(R,x),"Flow.A",S,x),"Flow.B",T,x);
  const want={ok:true,result,row:row(expected),trace:[]};
  const previous=oldRun(source,"main","normal","core");
  if(!eq(previous,want))nestedBroad++;
  check("nested concrete "+i+","+j+","+k+","+x,measured(source),want);
 }
}
// Exact independent prior raw workload expected semantics; H no selector variants.
for(const [source,names] of [[wide.scheduler,["main","invalid","stopped","none"]],[wide.reconciliation,["main","conflict","none"]],[scopeSources.core,["selected","bypassed","matched","unmatched","success","nested","recovered","reclassified","eager","mapStop"]]]){
 for(const name of names)check("prior concrete runtime and rows "+name,measured(source,name),oldRun(source,name,"normal","core"));
}
// A repeated same-label test: two calls share the same callback row, preserving correlation.
const shared=declarations+higher+`fn same(f,x){nested(f,f,f,x)}`;
for(let i=0;i<8;i++){
 const R=subsets[i],source=shared+callback("f0",R)+"fn main(){same(f0,0)}";
 const expected=abstractHandle(abstractHandle(R,"Flow.A",R),"Flow.B",R);
 const result=actualHandle(actualHandle(actualCallback(R,0),"Flow.A",R,0),"Flow.B",R,0);
 check("shared substitution "+i,measured(source),{ok:true,result,row:row(expected),trace:[]});
}
// Nested rethrow and repeated guards collapse duplicates and supersets.
const repeated=declarations+`
fn repeat(f,x){handle {handle{f(x)} with{Flow.A(v)=>{raise Flow.A(v)};}} with{Flow.A(w)=>{raise Flow.A(w)};}}
`;
for(let i=0;i<8;i++){
 const R=subsets[i],source=repeated+callback("f0",R)+"fn main(){repeat(f0,0)}";
 check("idempotent guard "+i,measured(source),{ok:true,result:actualCallback(R,0),row:row(R),trace:[]});
}
// One branch implies the other's C condition, so redundant C conjunctions
// must disappear from canonical antichain, without taking constant if branches.
const redundant=declarations+`
fn redundant(f,g,x){
  if true {handle {f(x)} with {Flow.A(v)=>{raise Flow.C(v)};}}
  else {handle {f(x)} with {Flow.A(v)=>{handle {g(x)} with {Flow.B(w)=>{raise Flow.C(w)};}};}}
}
`;
const redundancy=analyze(redundant,"normal","core");collect();
if(redundancy.ok){
 const c=redundancy.signatures.redundant.row.conditions.find(x=>x.label==="Flow.C");
 check("antichain absorbs redundant C conjunctions",c?.terms.map(t=>t.length),[1]);
}else check("antichain analysis",redundancy,{ok:true});
for(let i=0;i<8;i++)for(let j=0;j<8;j++){
 const R=subsets[i],S=subsets[j],branchA=abstractHandle(R,"Flow.A",["Flow.C"]),
 branchB=abstractHandle(R,"Flow.A",abstractHandle(S,"Flow.B",["Flow.C"])),
 expected=labels3.filter(l=>branchA.includes(l)||branchB.includes(l));
 check("antichain symbolic "+i+","+j,abstractRows(redundancy,"redundant",[R,S]),expected);
}
const caps=[];
function capProgram(depth,width){
 const fns=Array.from({length:depth},(_,i)=>Array.from({length:width},(_,j)=>"f"+i+"_"+j));
 const args=fns.flat().concat("x");
 let body="raise Flow.C(7)";
 for(let i=depth-1;i>=0;i--){
  const call=fns[i].map(n=>n+"(x)*1").join("+");
  body="handle {"+call+"} with {Flow.A(v"+i+")=>{"+body+"};}";
 }
 return declarations+"fn blow("+args.join(",")+"){"+body+"}";
}
const overflowTerms=capProgram(7,2),overflowAtoms=capProgram(17,1);
for(const [name,source] of [["terms",overflowTerms],["atoms",overflowAtoms]]){
 const z=analyze(source,"normal","core"),m=rowMetrics();caps.push({name,diagnostic:z,metrics:m});
 check("fail closed cap "+name,z.ok?z:z.diagnostic.code,"I_ROW_COMPLEXITY");
 check("located cap "+name,z.ok?false:z.diagnostic.line>0&&z.diagnostic.column>0,true);
}
const negative=[
 ["absent arm",declarations+"fn main(){handle {1} with{Flow.A(v)=>{v};}}","T_UNUSED_ARM"],
 ["wrong payload",declarations+"fn main(){raise Flow.B(false)}","I_TYPE"],
 ["mixed bound syntax","outcome E.A Int;fn h<r>(f:(Int)->Int !{r,E.A}){f(1)}","T_ROW_SHAPE"],
 ["unknown selector removed",declarations+"fn main(){ensure {1} on Flow.A {unit} always{unit}}","P_SELECTOR_UNSUPPORTED"],
 ["wrong cleanup row",declarations+"fn main(){ensure {1} always{raise Flow.A(1)}}","T_CLEANUP_ROW"]
];
for(const [name,s,c] of negative){const a=analyze(s,"normal","core");check("refusal "+name,a.ok?a:a.diagnostic.code,c);}
const mutantSource=(r,s)=>declarations+callback("f0",r)+callback("f1",s)+higher+"fn main(){guarded(f0,f1,5)}";
const mutants=[
 ["dropGuard",mutantSource([],["Flow.B"]),ok("5",[])],
 ["wrongGuard",mutantSource(["Flow.A"],["Flow.C"]),ok("5",["Flow.C"])],
 ["unionGuard",mutantSource(["Flow.A"],[]),ok("5",[])],
 ["wrongSubstitution",mutantSource(["Flow.A"],["Flow.C"]),ok("5",["Flow.C"])]
].map(([mode,source,expected])=>{const actual=run(source,"main",mode,"core");return {mode,killed:!eq(actual,expected),actual,expected};});
const unsafe=analyze(overflowTerms,"unsafeCap","core");
mutants.push({mode:"unsafeCap",killed:unsafe.ok,actual:unsafe.ok?{ok:true,signature:unsafe.signatures.blow}:unsafe,expected:"I_ROW_COMPLEXITY"});
const guide=`outcome Work.Current Int;
fn choose(n){if n==0 {raise Work.Current(n)} else {n*1}}
fn selective(f,n){
  ensure {
    handle {f(n)} with {Work.Current(v)=>{let ran=note("selected");raise Work.Current(v)};}
  } always {note("exit")}
}
fn passive(f,n){ensure {f(n)} always {note("exit")}}
fn main(){selective(choose,0)}`;
check("guide exact executable",measured(guide),raised("Work.Current","0",["Work.Current"],["selected","exit"]));
const oldSymbolic=oldAnalyze(declarations+higher,"normal","core");
const passed=results.filter(r=>r.passed).length,killed=mutants.filter(r=>r.killed).length;
console.log(JSON.stringify({passed,total:results.length,killed,mutants:mutants.length,oldBroad:{guarded:guardedBroad,nested:nestedBroad},metrics,oldSymbolicBytes:JSON.stringify(oldSymbolic).length,conditionalSymbolicBytes:JSON.stringify(symbolic).length,symbolic,oldSymbolic,caps,results,mutationResults:mutants},null,2));
if(passed!==results.length||killed!==mutants.length)process.exitCode=1;
