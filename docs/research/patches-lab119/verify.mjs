import {analyze,run} from "./outcome.mjs";
import {scheduler,reconciliation,order,callbacks,payload} from "./examples.mjs";
// Independent expected values and row sets. No implementation helpers imported.
const row=(labels=[],tails=[])=>({labels:[...labels].sort(),tails});
const tail=(variable,...except)=>({variable,except:[...except].sort()});
const success=(value,labels=[],trace=[])=>({ok:true,result:{kind:"success",value},row:row(labels),trace});
const outcome=(label,classification,payload,labels=[label],trace=[])=>({ok:true,result:{kind:"outcome",label,classification,payload},row:row(labels),trace});
const normalize=x=>Array.isArray(x)?x.map(normalize):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,normalize(x[k])])):x;
const equal=(a,b)=>JSON.stringify(normalize(a))===JSON.stringify(normalize(b));
const results=[];
function check(name,actual,expected){results.push({name,passed:equal(actual,expected),actual,expected});}
function test(name,source,entry,expected){check(name,run(source,entry),expected);}
function signature(name,source,fn,expected){
  const a=analyze(source);check(name,a.ok?a.signatures[fn].row:a,expected);
}
// A separate simple reference implementation, no interpreter or row helpers.
function planReference(jobs){
  const decisions=[];
  for(const [id,current,target] of jobs){
    if(target<0)return {label:"Plan.Invalid",payload:{id:String(id),target:String(target)}};
    decisions.push({id:String(id),action:current===target?"current":"changed",revision:String(target)});
  }
  return decisions;
}
const jobs=[[1,4,4],[2,1,3],[3,7,8],[4,0,0],[5,4,3]];
const badJobs=[[1,4,4],[2,1,3],[3,7,-1],[4,0,0]];
const bad=planReference(badJobs);
test("scheduler mixed changes",scheduler,"main",success(planReference(jobs),["Plan.Invalid"]));
test("scheduler first invalid and no partial list",scheduler,"failing",outcome(bad.label,"fail",bad.payload));
test("scheduler explicit failure classification",scheduler,"classifyBad",success([{id:"3",action:"invalid",revision:"-1"}]));
test("scheduler empty",scheduler,"none",success([],["Plan.Invalid"]));
signature("scheduler inferred choice",scheduler,"choose",row(["Plan.Current","Plan.Invalid"]));
signature("scheduler polymorphic subtraction",scheduler,"recoverCurrent",row([],[tail("recoverCurrent/r","Plan.Current")]));
function reconciliationReference(entries){
  let unchanged=0;const edits=[];
  for(const [key,expected,seen,desired] of entries){
    if(expected!==seen)return {label:"Diff.Conflict",payload:{key,expected:String(expected),seen:String(seen)}};
    if(seen===desired)unchanged++;else edits.push({key,expected:String(expected),seen:String(seen),desired:String(desired)});
  }
  return {unchanged:String(unchanged),edits};
}
const entries=[["a",1,1,1],["b",3,3,4],["a",5,5,5],["c",2,2,7]];
const conflicted=reconciliationReference([["a",1,1,1],["b",3,3,4],["c",9,2,7]]);
test("reconciliation ordered duplicates",reconciliation,"main",success(reconciliationReference(entries),["Diff.Conflict"]));
test("reconciliation first conflict, no partial report",reconciliation,"conflict",outcome(conflicted.label,"fail",conflicted.payload));
test("reconciliation empty",reconciliation,"none",success(reconciliationReference([]),["Diff.Conflict"]));
signature("reconciliation callback row",reconciliation,"reconcile",row([],[tail("reconcile/r","Diff.Same")]));
test("ordered first outcome",order,"main",outcome("Flow.First","fail","1",["Flow.First","Flow.Second"]));
test("failure cleanup ordering",order,"cleaned",outcome("Flow.First","fail","1",["Flow.First"],["body","onfail","always"]));
test("alternative not failure",order,"alternative",outcome("Flow.Current","alt","7",["Flow.Current"],["always"]));
test("simulated cancel not failure",order,"canceled",outcome("Flow.Stop","cancel","9",["Flow.Stop"],["always"]));
test("success cleanup",order,"succeed",success("4",[],["always"]));
test("nested cleanup before recovery",order,"nested",success("7",[],["inner-fail","inner-always","handle"]));
test("exact matching not wildcard",order,"exactLabel",outcome("Flow.First","fail","2"));
test("handler rethrow escapes",order,"rethrow",outcome("Flow.First","fail","8"));
test("polymorphic shared row",callbacks,"main",success("5",["R.B"]));
test("polymorphic caught alternative",callbacks,"zero",success("0",["R.B"]));
test("polymorphic uncaught error",callbacks,"other",outcome("R.B","fail","0"));
test("polymorphic nested subtraction",callbacks,"nested",success("0"));
test("closed row upper bound",callbacks,"narrowed",success("1",["R.A","R.B"]));
signature("shared inferred symbolic row",callbacks,"shared",row([],[tail("shared/r","R.A")]));
signature("nested symbolic row",callbacks,"handleTwice",row([],[tail("handleTwice/q","R.A")]));
test("arbitrary nested typed payload",payload,"main",success("6"));
const masks=`
outcome R.A alt Int;
outcome R.B fail Int;
fn choice(x:Int)->Int { if x==0 {raise R.A(x)} else {if x==1 {raise R.B(x)} else {x}} }
fn mergeMasks<r>(f:(Int)->Int !{r}, x:Int)->Int {
  let a=handle {f(x)} with {R.A(a0)=>{a0};};
  let b=handle {f(x)} with {R.B(b0)=>{b0};};
  a+b
}
fn main()->Int {mergeMasks(choice,2)}
`;
signature("mask intersection",masks,"mergeMasks",row([],[tail("mergeMasks/r")]));
test("mask intersection substitution",masks,"main",success("4",["R.A","R.B"]));
// Full finite cross-product of row unions, 16 actual textual programs.
const variants=[[],["R.A"],["R.B"],["R.A","R.B"]];
function callback(name,labels){
  const body=labels.reduceRight((acc,label,i)=>"if x=="+i+" {raise "+label+"(x)} else {"+acc+"}","x");
  return "fn "+name+"(x:Int)->Int { "+body+" }";
}
for(let i=0;i<variants.length;i++)for(let j=0;j<variants.length;j++){
  const s=`outcome R.A alt Int;outcome R.B fail Int;
  ${callback("first",variants[i])}
  ${callback("second",variants[j])}
  fn combined<r>(f:(Int)->Int !{r},g:(Int)->Int !{r},n:Int)->Int{
    handle {f(n)+g(n)} with{R.A(v)=>{v};}
  }
  fn main()->Int{combined(first,second,2)}`;
  const expectedLabels=[...new Set([...variants[i],...variants[j]])].filter(x=>x!=="R.A");
  test("row combination "+i+","+j,s,"main",success("4",expectedLabels));
}
const refusals=[
 ["duplicate label","outcome A.B alt Int; outcome A.B fail Int;","T_DUP_LABEL"],
 ["unqualified label","outcome A alt Int;","P_LABEL"],
 ["wrong payload","outcome A.B fail Int; fn main()->Int{raise A.B(\"bad\")}","T_TYPE"],
 ["absent closed arm","outcome A.B alt Int; fn main()->Int{handle {7} with {A.B(n)=>{n};}}","T_UNUSED_ARM"],
 ["duplicate arm","outcome A.B alt Int; fn main()->Int{handle {raise A.B(1)} with {A.B(n)=>{n}; A.B(m)=>{m};}}","T_DUP_ARM"],
 ["arm result mismatch","outcome A.B alt Int; fn main()->Int{handle {if true {1} else {raise A.B(1)}} with {A.B(n)=>{\"bad\"};}}","T_TYPE"],
 ["closed callback wrong outcome","outcome A.B alt Int;outcome A.C fail Int; fn f(x:Int)->Int{raise A.C(x)} fn g(h:(Int)->Int !{A.B})->Int{h(0)} fn main()->Int{g(f)}","T_CALLBACK_ROW"],
 ["unbound row","fn f(h:(Int)->Int !{r})->Int{h(0)}","T_ROW_VAR"],
 ["generic value unsupported","fn g<r>(h:(Int)->Int !{r})->Int{h(0)} fn main()->Int{let alias=g;1}","T_POLYMORPHIC_VALUE"],
 ["wrong ordinary callback type","fn f(x:Text)->Int{1} fn g(h:(Int)->Int !{})->Int{h(0)} fn main()->Int{g(f)}","T_CALLBACK_TYPE"],
 ["mixed row annotation","outcome A.B alt Int; fn g<r>(h:(Int)->Int !{r,A.B})->Int{h(0)}","T_ROW_SHAPE"],
 ["undetermined row","fn g<r>(n:Int)->Int{n}","T_ROW_UNBOUND"],
 ["cleanup cannot raise","outcome A.B fail Int; fn main()->Int{ensure {1} always {raise A.B(1)}}","T_CLEANUP_ROW"],
 ["cleanup must return unit","fn main()->Int{ensure {1} always {2}}","T_TYPE"],
 ["undefined function","fn main()->Int{magic()}","T_NAME"],
 ["ambiguous empty list","fn main()->[Int]{[]}","T_EMPTY_LIST"],
 ["duplicate record fields","fn main()->{x:Int}{#{x:1,x:2}}","T_DUPLICATE"],
 ["reserved function name","fn cancel()->Int{1}","P_NAME"],
 ["malformed syntax","fn main()->Int{(1+2}","P_EXPECT"]
];
for(const [name,source,code] of refusals){
 const actual=run(source);
 check("refuse "+name,actual.ok?actual:{code:actual.diagnostic.code,located:actual.diagnostic.line>0&&actual.diagnostic.column>0},{code,located:true});
 results[results.length-1].diagnostic=actual.ok?null:actual.diagnostic;
}
const guideExample=`
type Job = {id:Int, revision:Int};
outcome Work.Current alt Job;
outcome Work.Invalid fail Text;
fn choose(j:Job) -> Int {
  if j.revision < 0 { raise Work.Invalid("negative") } else {
    if j.revision == 0 { raise Work.Current(j) } else { j.revision+1 }
  }
}
fn currentAsRevision<r>(f:(Job)->Int !{r}, j:Job) -> Int {
  handle { f(j) } with { Work.Current(same) => { same.revision }; }
}
fn main() -> Int { currentAsRevision(choose,#{id:7,revision:0}) }
`;
test("guide example",guideExample,"main",success("0",["Work.Invalid"]));
// Repeated evaluations must have independent traces and state.
test("repeat after other executions",order,"cleaned",outcome("Flow.First","fail","1",["Flow.First"],["body","onfail","always"]));
test("trace isolated after prior runs",scheduler,"main",success(planReference(jobs),["Plan.Invalid"]));
const traversal=`
outcome Do.Stop fail Int;
fn visit(n:Int)->Int{
  let logged=note("visit");
  if n==2 {raise Do.Stop(n)} else {n}
}
fn main()->[Int]{map([1,2,3],visit)}
fn recordOrder()->{a:Int,b:Int}{
  #{a:visit(2),b:visit(3)}
}
fn skip()->Bool {false && (visit(2)==0)}
`;
test("map first failure stops later visits",traversal,"main",outcome("Do.Stop","fail","2",["Do.Stop"],["visit","visit"]));
test("record field order and first failure",traversal,"recordOrder",outcome("Do.Stop","fail","2",["Do.Stop"],["visit"]));
test("boolean short-circuit preserves dormant row",traversal,"skip",success(false,["Do.Stop"]));
const mutantCases=[
 ["dropTail",callbacks,"main",success("5",["R.B"])],
 ["swallowAll",order,"exactLabel",outcome("Flow.First","fail","2")],
 ["eagerLater",order,"main",outcome("Flow.First","fail","1",["Flow.First","Flow.Second"])],
 ["cleanupAlt",order,"alternative",outcome("Flow.Current","alt","7",["Flow.Current"],["always"])],
 ["cleanupOrder",order,"cleaned",outcome("Flow.First","fail","1",["Flow.First"],["body","onfail","always"])]
];
const mutations=mutantCases.map(([mode,s,entry,expected])=>{
 const actual=run(s,entry,mode);
 return {mode,killed:!equal(actual,expected),actual,expected};
});
const passed=results.filter(x=>x.passed).length,killed=mutations.filter(x=>x.killed).length;
console.log(JSON.stringify({passed,total:results.length,killed,mutants:mutations.length,results,mutations},null,2));
if(passed!==results.length||killed!==mutations.length)process.exitCode=1;
