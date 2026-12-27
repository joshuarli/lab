import {analyze,run} from "./inferred.mjs";
import {run as runV2} from "../patches-lab124/inferred.mjs";
import * as v2 from "../patches-lab124/expanded.mjs";
import * as wide from "./expanded.mjs";
import {scopeSources,scopeV2,planReports,typedDiffReports,labels3,subsets,finiteSource} from "./scope-fixtures.mjs";
const norm=x=>Array.isArray(x)?x.map(norm):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;
const equal=(a,b)=>JSON.stringify(norm(a))===JSON.stringify(norm(b));
const row=labels=>({labels:[...labels].sort(),tails:[]});
const yes=(value,labels,trace=[])=>({ok:true,result:{kind:"success",value},row:row(labels),trace});
const raised=(label,payload,labels,trace=[])=>({ok:true,result:{kind:"outcome",label,payload},row:row(labels),trace});
const records=[];function check(name,actual,expected){records.push({name,passed:equal(actual,expected),actual,expected});}
function eraseGlobalClass(r){
 if(!r.ok||r.result.kind!=="outcome")return r;
 const {classification,...result}=r.result;
 return {...r,result};
}
const all=labels3;
const cases=[
 ["selected",raised("Flow.A","0",all,["selected","always"])],
 ["bypassed",raised("Flow.A","0",all,["always"])],
 ["matched",raised("Flow.C","2",all,["selected","always"])],
 ["unmatched",raised("Flow.B","1",all,["always"])],
 ["success",yes("5",all,["always"])],
 ["nested",raised("Flow.A","0",all,["inner","inner-always","outer","outer-always"])],
 ["recovered",yes("1",["Flow.B","Flow.C"],["selected","always","recovered"])],
 ["reclassified",raised("Flow.B","7",["Flow.B","Flow.C"],["new","always"])],
 ["eager",raised("Flow.A","0",all,["selected","always"])],
 ["mapStop",raised("Flow.A","0",all,["visit","selected","always"])]
];
for(const [entry,expected] of cases){
 check("S "+entry,run(scopeSources.selector,entry,"normal","selector"),expected);
 check("H "+entry,run(scopeSources.core,entry,"normal","core"),expected);
 const r=runV2(scopeV2,entry);
 // Preserve raw V2 result as a separate receipt; project only for classless identity check.
 check("V2 "+entry,eraseGlobalClass(r),expected);
 records[records.length-1].classifiedV2=r;
}
const precision={selector:{minimal:0,observations:0,exactPredicted:0},core:{minimal:0,observations:0,exactPredicted:0}};
const overapproxPairs=new Set();
for(let i=0;i<subsets.length;i++)for(let j=0;j<subsets.length;j++){
 const selected=subsets[i],possible=subsets[j];
 for(let n=0;n<=possible.length;n++){
  const label=possible[n],trace=label&&selected.includes(label)?["selected","always"]:["always"];
  const least=label?raised(label,String(n),possible,trace):yes(String(n),possible,trace);
  for(const arm of ["selector","core"]){
   const source=finiteSource(arm,selected,possible,n),actual=run(source,"main","normal",arm);
   const predictedLabels=arm==="selector"?possible:[...new Set([...possible,...selected])];
   const predicted={...least,row:row(predictedLabels)};
   // Normative runtime/trace oracle independent of type solver outcome row.
   const runtime=actual.ok?{ok:true,result:actual.result,trace:actual.trace}:actual;
   check("runtime "+arm+" "+i+","+j+","+n,runtime,{ok:true,result:least.result,trace});
   precision[arm].observations++;
   if(equal(actual,least))precision[arm].minimal++;
   else if(arm==="core")overapproxPairs.add(i+","+j);
   if(equal(actual,predicted))precision[arm].exactPredicted++;
   check("row prediction "+arm+" "+i+","+j+","+n,actual,predicted);
  }
 }
}
// Freeze the mathematical predictions based on exhaustive subset counting, not test output.
check("S exact minimum",precision.selector,{minimal:160,observations:160,exactPredicted:160});
check("H adverse precision",precision.core,{minimal:81,observations:160,exactPredicted:160});
check("H overapproximate pairs",overapproxPairs.size,37);
const symbolic=()=>{
 const s=analyze(scopeSources.selector,"normal","selector"),h=analyze(scopeSources.core,"normal","core");
 return {selector:s.ok?{labels:s.signatures.both.row.labels,masks:s.signatures.both.row.tails.map(t=>t.except)}:s,
 core:h.ok?{labels:h.signatures.both.row.labels,masks:h.signatures.both.row.tails.map(t=>t.except)}:h};
};
check("symbolic precision distinction",symbolic(),{selector:{labels:[],masks:[[]]},core:{labels:["Flow.A","Flow.C"],masks:[[]]}});
// Explicit external-classification ordinary data adapters and byte counts.
const planCases=[["main","reportMain",wide.jobs],["invalid","reportInvalid",wide.invalidJobs],["stopped","reportStopped",wide.stoppedJobs],["none","reportNone",[]]];
const diffCases=[["main","reportMain",wide.entries],["conflict","reportConflict",wide.conflicts],["none","reportNone",[]]];
function planReport(reference){
 return reference[0]==="ok"?{kind:"ok",label:"",payload:"",decisions:reference[1]}:{kind:reference[0],label:reference[1],payload:reference[2],decisions:[]};
}
function diffReport(reference){
 return reference[0]==="ok"?{kind:"ok",label:"",payload:"",same:reference[1].same,changes:reference[1].changes}:{kind:reference[0],label:reference[1],payload:reference[2],same:"0",changes:[]};
}
const expectedRaw=reference=>reference[0]==="ok"?{kind:"success",value:reference[1]}:{kind:"outcome",label:reference[1],payload:reference[2]};
for(const [entry,report,rows] of planCases){
 const reference=wide.planReference(rows),wanted=expectedRaw(reference);
 for(const arm of ["selector","core"]){
  check("plan raw "+arm+" "+entry,run(wide.scheduler,entry,"normal",arm),{ok:true,result:wanted,row:row(["Plan.Invalid","Plan.Stopped"]),trace:[]});
  check("plan explicit class adapter "+arm+" "+entry,run(wide.scheduler+planReports,report,"normal",arm),yes(planReport(reference),[]));
 }
 const actual=runV2(v2.scheduler,entry);
 check("V2 plan global class "+entry,actual,{ok:true,result:reference[0]==="ok"?wanted:{...wanted,classification:reference[0]},row:row(["Plan.Invalid","Plan.Stopped"]),trace:[]});
}
for(const [entry,report,rows] of diffCases){
 const reference=wide.reconcileReference(rows),wanted=expectedRaw(reference);
 for(const arm of ["selector","core"]){
  check("diff raw "+arm+" "+entry,run(wide.reconciliation,entry,"normal",arm),{ok:true,result:wanted,row:row(["Diff.Conflict"]),trace:[]});
  check("diff explicit class adapter "+arm+" "+entry,run(wide.reconciliation+typedDiffReports,report,"normal",arm),yes(diffReport(reference),[]));
 }
 const actual=runV2(v2.reconciliation,entry);
 check("V2 diff global class "+entry,actual,{ok:true,result:reference[0]==="ok"?wanted:{...wanted,classification:reference[0]},row:row(["Diff.Conflict"]),trace:[]});
}
const refuses=[
 ["S unknown selector","selector","outcome E.A Int;fn main(){ensure {raise E.A(2)} on E.B {unit} always{unit}}","T_UNKNOWN_LABEL"],
 ["S duplicate selector","selector","outcome E.A Int;fn main(){ensure {raise E.A(2)} on E.A,E.A {unit} always{unit}}","T_DUP_SELECTOR"],
 ["S impossible selector","selector","outcome E.A Int;fn main(){ensure {1} on E.A {unit} always{unit}}","T_UNUSED_SELECTOR"],
 ["S invalid selected type","selector","outcome E.A Int;fn main(){ensure {raise E.A(2)} on E.A {1} always{unit}}","I_TYPE"],
 ["S selected cleanup raises","selector","outcome E.A Int;fn main(){ensure {raise E.A(2)} on E.A {raise E.A(3)} always{unit}}","T_CLEANUP_ROW"],
 ["H selector syntax removed","core","outcome E.A Int;fn main(){ensure {raise E.A(2)} on E.A {unit} always{unit}}","P_SELECTOR_UNSUPPORTED"],
 ["H invalid always cleanup","core","outcome E.A Int;fn main(){ensure {1} always{raise E.A(2)}}","T_CLEANUP_ROW"],
 ["H impossible handler","core","outcome E.A Int;fn main(){handle {1} with{E.A(n)=>{n};}}","T_UNUSED_ARM"],
 ["S old global annotation removed","selector","outcome E.A fail Int;fn main(){raise E.A(1)}","P_EXPECT"],
 ["H wrong payload","core","outcome E.A Int;fn main(){raise E.A(false)}","I_TYPE"],
 ["S wrong payload","selector","outcome E.A Int;fn main(){raise E.A(false)}","I_TYPE"],
 ["S global onfail removed","selector","outcome E.A Int;fn main(){ensure {raise E.A(1)} onfail{unit} always{unit}}","P_EXPECT"],
 ["H wrong handler success type","core","outcome E.A Int;fn main(){handle {if true {1} else {raise E.A(2)}} with{E.A(n)=>{false};}}","I_TYPE"]
];
for(const [name,arm,source,code] of refuses){const a=analyze(source,"normal",arm);check("refusal "+name,a.ok?a:a.diagnostic.code,code);}
const guide_selector=`outcome Work.Current Int;
fn choose(n){if n==0 {raise Work.Current(n)} else {n*1}}
fn selective(f,n){
  ensure {f(n)} on Work.Current {note("selected")} always {note("exit")}
}
fn passive(f,n){
  ensure {f(n)} always {note("exit")}
}
fn main(){selective(choose,0)}`;
check("guide selector",run(guide_selector,"main","normal","selector"),raised("Work.Current","0",["Work.Current"],["selected","exit"]));
const guide_core=`outcome Work.Current Int;
fn choose(n){if n==0 {raise Work.Current(n)} else {n*1}}
fn selective(f,n){
  ensure {
    handle {f(n)} with {Work.Current(v)=>{let ran=note("selected");raise Work.Current(v)};}
  } always {note("exit")}
}
fn passive(f,n){ensure {f(n)} always {note("exit")}}
fn main(){selective(choose,0)}`;
check("guide core",run(guide_core,"main","normal","core"),raised("Work.Current","0",["Work.Current"],["selected","exit"]));
const mutants=[
 ["selector","wrongSelector",scopeSources.selector,"bypassed",cases[1][1]],
 ["selector","subtractSelector",scopeSources.selector,"selected",cases[0][1]],
 ["selector","cleanupOrder",scopeSources.selector,"selected",cases[0][1]],
 ["selector","eagerLater",scopeSources.selector,"eager",cases[8][1]],
 ["core","swallowAll",scopeSources.core,"bypassed",cases[1][1]],
 ["core","alwaysBeforeBody",scopeSources.core,"nested",cases[5][1]],
 ["core","eagerLater",scopeSources.core,"eager",cases[8][1]],
 ["core","dropTail",finiteSource("core",["Flow.A"],["Flow.B"],0),"main",raised("Flow.B","0",["Flow.A","Flow.B"],["always"])]
].map(([arm,mode,source,entry,expected])=>{const actual=run(source,entry,mode,arm);return {arm,mode,killed:!equal(actual,expected),actual,expected};});
const size=s=>({chars:s.length,words:s.trim().split(/\s+/).length});
const sizes={
 scopeV2:size(scopeV2),scopeS:size(scopeSources.selector),scopeH:size(scopeSources.core),
 expandedV2:size(v2.scheduler+v2.reconciliation),
 expandedClassless:size(wide.scheduler+wide.reconciliation),
 reportAdapters:size(planReports+typedDiffReports),
 adaptedClassless:size(wide.scheduler+wide.reconciliation+planReports+typedDiffReports)
};
const passed=records.filter(x=>x.passed).length,killed=mutants.filter(x=>x.killed).length;
console.log(JSON.stringify({passed,total:records.length,killed,mutants:mutants.length,precision,overapproxPairs:[...overapproxPairs],sizes,records,mutationResults:mutants},null,2));
if(passed!==records.length||killed!==mutants.length)process.exitCode=1;
