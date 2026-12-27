import {run as v7,analyze as a7} from "./inferred.mjs";
import {run as v6,analyze as a6} from "../patches-lab166/inferred.mjs";
import {programs as catalog,entry as catalogEntry,fixtures as catalogFixtures,labels as catalogLabels} from "../lab174-contracts/model.mjs";
import {oracle as catalogOracle} from "../lab174-contracts/oracle.mjs";
import {programs as graph,report as graphReport,input as graphInput} from "../lab150-graph/planner.mjs";
import {fixtures as graphFixtures} from "../lab150-graph/fixture-gen.mjs";
import {oracle as graphOracle} from "../lab150-graph/oracle.mjs";
const records=[];
const norm=x=>Array.isArray(x)?x.map(norm):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;
const eq=(a,b)=>JSON.stringify(norm(a))===JSON.stringify(norm(b));
const check=(name,actual,expected)=>records.push({name,passed:eq(actual,expected),actual,expected});
const row=labels=>({labels:[...labels].sort(),tails:[]});
const ok=(value,labels=[],trace=[])=>({ok:true,result:{kind:"success",value},row:row(labels),trace});
const err=(label,payload,labels,trace=[])=>({ok:true,result:{kind:"outcome",label,payload},row:row(labels),trace});
const run6=s=>v6(s,"main","normal","core"),run7=(s,mode="normal")=>v7(s,"main",mode,"core");
// Bounded mechanical translation for these exact previously frozen fixture sources.
// The only matched construct is handle followed by brace. Braces in string literals
// and line comments do not participate. Fresh binder chosen absent from whole source.
function translate(source){
 let serial=0;
 function endBrace(s,at){
  let depth=0,quoted=false;
  for(let i=at;i<s.length;i++){
   const c=s[i];
   if(quoted){if(c==="\\")i++;else if(c==='"')quoted=false;continue;}
   if(c==='"'){quoted=true;continue;}
   if(s.slice(i,i+2)==="//"){const end=s.indexOf("\n",i);i=end<0?s.length:end;continue;}
   if(c==="{")depth++;if(c==="}"&&--depth===0)return i;
  }
  throw Error("unbalanced fixture braces");
 }
 function lower(s){
  const m=/\bhandle\s*\{/.exec(s);if(!m)return s;
  const at=m.index+m[0].length-1,b=endBrace(s,at);
  const withMatch=/^\s*with\s*\{/.exec(s.slice(b+1));if(!withMatch)throw Error("fixture handler");
  const ar=b+withMatch[0].length,end=endBrace(s,ar);
  let id;do{id="__lab184_value_"+serial++;}while(source.includes(id));
  return s.slice(0,m.index)+"case capture(fun(){"+lower(s.slice(at+1,b))+"}) with {success("+id+")=>{"+id+"};"+lower(s.slice(ar+1,end))+" otherwise;}"+lower(s.slice(end+1));
 }
 return lower(source);
}
const catalogBefore=catalog.precise,catalogDerived=translate(catalogBefore);
const oldHead=` handle {
  let d=resume(c);
  report("change",d.key,d.current,d.target,"","")
 } with {`;
const directHead=` case c with {success(d)=>{report("change",d.key,d.current,d.target,"","")};`;
if(catalogBefore.split(oldHead).length!==2)throw Error("catalog head drift");
const catalogDirect=translate(catalogBefore.replace(oldHead,directHead));
for(const f of catalogFixtures)for(const mode of ["collect","replay"]){
 const ref=catalogOracle(f,mode),want={ok:true,result:ref.result,row:row(mode==="collect"?[]:catalogLabels),trace:ref.trace};
 for(const [arm,source,run] of [["V6",catalogBefore,run6],["derived",catalogDerived,run7],["direct",catalogDirect,run7]])
  check("catalog "+f.id+" "+mode+" "+arm,run(source+catalogEntry(f,mode)),want);
}
const graphLabels=["Graph.Cycle","Graph.Duplicate","Graph.DuplicateDep","Graph.Missing","Graph.Negative","Graph.Self","Job.Stop"];
const graphBefore=graph.H,graphDerived=translate(graphBefore),reportDerived=translate(graphReport);
for(const f of graphFixtures){
 const ref=graphOracle(f),want={ok:true,result:ref.kind==="success"?{kind:"success",value:ref.value}:{kind:"outcome",label:ref.label,payload:ref.payload},row:row(graphLabels),trace:ref.trace};
 const rep=ref.kind==="success"?{kind:"ok",label:"",payload:[],classification:"",decisions:ref.value}:
  {kind:"transfer",label:ref.label,payload:Array.isArray(ref.payload)?ref.payload:[ref.payload],classification:ref.classification,decisions:[]};
 for(const [name,source,report,run] of [["V6",graphBefore,graphReport,run6],["derived",graphDerived,reportDerived,run7]]){
  check("graph "+f.id+" raw "+name,run(source+graphInput(f)),want);
  check("graph "+f.id+" report "+name,run(source+report+graphInput(f,true)),ok(rep,[],ref.trace));
 }
}
const names=["Data.A","Data.B","Data.C"],decs="outcome Data.A Int; outcome Data.B Int; outcome Data.C Int;";
const subsets=Array.from({length:8},(_,i)=>names.filter((_,j)=>i&(1<<j)));
const cb=(name,ls)=>"fn "+name+"(x){let t=note("+JSON.stringify(name)+");"+ls.reduceRight((r,l,i)=>"if x=="+i+" {raise "+l+"(x)} else {"+r+"}","x*1")+"}";
const higher="fn both(f,g,x){handle {f(x)} with {Data.A(v)=>{g(x)};}}";
const directHigher="fn both(f,g,x){case capture(fun(){f(x)}) with {success(v)=>{v};Data.A(v)=>{g(x)};otherwise;}}";
function seen(ls,x){return x<ls.length?{kind:"outcome",label:ls[x],payload:String(x)}:{kind:"success",value:String(x)};}
for(const R of subsets)for(const S of subsets)for(const x of [0,1,9]){
 const first=seen(R,x),second=first.kind==="outcome"&&first.label==="Data.A",ref=second?seen(S,x):first;
 const labels=names.filter(l=>(l!=="Data.A"&&R.includes(l))||(R.includes("Data.A")&&S.includes(l)));
 const prefix=decs+cb("first",R)+cb("second",S),entry="fn main(){both(first,second,"+x+")}";
 const want={ok:true,result:ref,row:row(labels),trace:second?["first","second"]:["first"]};
 check("rows "+R+" "+S+" "+x+" V6",run6(prefix+higher+entry),want);
 check("rows "+R+" "+S+" "+x+" V7",run7(prefix+directHigher+entry),want);
}
const focused=decs+`
fn pick(n:Int){ensure{let entered=note("body");if n==0 {raise Data.A(7)} else {if n==1 {raise Data.B(8)} else {n}}} always{note("cleanup")}}
fn acquired()->Captured[Int,!{Data.A}]{let enter=note("acquire");raise Data.C(9)}
`;
const controls=[
 ["success transforms and notes once",'fn main(){let saved=capture(fun(){pick(2)});case saved with{success(v)=>{let t=note("success");v+1};Data.A(p)=>{p};otherwise;}}',ok("3",["Data.B"],["body","cleanup","success"])],
 ["selected exact payload",'fn main(){let saved=capture(fun(){pick(0)});case saved with{success(v)=>{v};Data.A(p)=>{let t=note("arm");p+1};otherwise;}}',ok("8",["Data.B"],["body","cleanup","arm"])],
 ["unmatched exact transfer",'fn main(){case capture(fun(){pick(1)}) with{success(v)=>{v};Data.A(p)=>{p};otherwise;}}',err("Data.B","8",["Data.B"],["body","cleanup"])],
 ["exhaustive no default",'fn main(){case capture(fun(){pick(1)}) with{success(v)=>{v};Data.A(p)=>{p};Data.B(p)=>{p+1};}}',ok("9",[],["body","cleanup"])],
 ["nested retransfer",'fn main(){case capture(fun(){case capture(fun(){pick(0)}) with{success(v)=>{v};Data.A(p)=>{let t=note("inner");raise Data.A(p)};otherwise;}}) with{success(v)=>{v};Data.A(p)=>{let t=note("outer");p};otherwise;}}',ok("7",["Data.B"],["body","cleanup","inner","outer"])],
 ["acquisition failure bypasses case",'fn main(){case acquired() with{success(v)=>{v};Data.A(p)=>{p};}}',err("Data.C","9",["Data.C"],["acquire"])],
 ["persistent stored reuse",'fn main(){let c=capture(fun(){pick(0)});let x=case c with{success(v)=>{v};Data.A(p)=>{p};otherwise;};case c with{success(v)=>{v};Data.A(p)=>{p+x};otherwise;}}',ok("14",["Data.B"],["body","cleanup"])],
 ["ordered first transfer",'fn main(){let a=case capture(fun(){pick(1)}) with{success(v)=>{v};Data.A(p)=>{p};otherwise;};let t=note("later");a}',err("Data.B","8",["Data.B"],["body","cleanup"])]
];
for(const [name,src,w] of controls)check(name,run7(focused+src),w);
const negatives=[
 ["missing success",'fn main(){case capture(fun(){pick(1)}) with{Data.A(p)=>{p};otherwise;}}',"T_CASE_SUCCESS"],
 ["duplicate success",'fn main(){case capture(fun(){pick(1)}) with{success(v)=>{v};success(z)=>{z};otherwise;}}',"T_DUP_ARM"],
 ["duplicate label",'fn main(){case capture(fun(){pick(1)}) with{success(v)=>{v};Data.A(p)=>{p};Data.A(q)=>{q};otherwise;}}',"T_DUP_ARM"],
 ["duplicate default",'fn main(){case capture(fun(){pick(1)}) with{success(v)=>{v};otherwise;otherwise;}}',"T_DUP_ARM"],
 ["unknown label",'fn main(){case capture(fun(){pick(1)}) with{success(v)=>{v};Data.Unknown(p)=>{p};otherwise;}}',"T_UNKNOWN_LABEL"],
 ["absent known label",'fn main(){case capture(fun(){pick(1)}) with{success(v)=>{v};Data.C(p)=>{p};otherwise;}}',"T_UNUSED_ARM"],
 ["omitted residual",'fn main(){case capture(fun(){pick(1)}) with{success(v)=>{v};Data.A(p)=>{p};}}',"T_CASE_RESIDUAL"],
 ["wrong arm payload use",'fn main(){case capture(fun(){pick(1)}) with{success(v)=>{v};Data.A(p)=>{p.key};otherwise;}}',"T_FIELD"],
 ["wrong branch type",'fn main(){case capture(fun(){pick(1)}) with{success(v)=>{v};Data.A(p)=>{"wrong"};otherwise;}}',"I_TYPE"],
 ["ordinary noncaptured",'fn main(){case 1 with{success(v)=>{v};}}',"T_CASE_TYPE"],
 ["old handler removed",'fn main(){handle{pick(1)} with{Data.A(p)=>{p};}}',"P_EXPECT"]
];
for(const [name,src,code] of negatives){const r=run7(focused+src);check(name,r.ok?r:r.diagnostic.code,code);}
for(const [mode,index] of [["caseTwice",0],["skipSuccess",0],["wrongOtherwise",2],["dropResidual",2]]){
 const [name,src,w]=controls[index];check("mutant "+mode,!eq(run7(focused+src,mode),w),true);
}
const guards=decs+cb("first",["Data.B"])+cb("second",["Data.C"])+directHigher+"fn main(){both(first,second,9)}";
check("mutant unconditional guard",!eq(run7(guards,"dropGuard"),ok("9",["Data.B"],["first"])),true);
const sizes=Object.fromEntries(Object.entries({catalogBefore,catalogDerived,catalogDirect,graphBefore,graphDerived,graphReport,reportDerived,higher,directHigher}).map(([k,s])=>[k,{bytes:Buffer.byteLength(s),words:s.trim().split(/\s+/).length}]));
const passed=records.filter(r=>r.passed).length;
console.log(JSON.stringify({passed,total:records.length,catalog:catalogFixtures.length,graph:graphFixtures.length,sizes,records},null,2));
if(passed!==records.length)process.exitCode=1;
