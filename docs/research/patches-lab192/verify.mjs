import {run as aRun,analyze as aAnalyze} from "../patches-lab166/inferred.mjs";
import {run as bRun,analyze as bAnalyze} from "./inferred.mjs";
import {programs,sections,fixtures,labels,main} from "./model.mjs";
import {oracle,wire} from "./oracle.mjs";
const norm=x=>Array.isArray(x)?x.map(norm):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;
const equal=(a,b)=>JSON.stringify(norm(a))===JSON.stringify(norm(b));
const records=[],wires={A:[],B:[]};
const check=(name,actual,expected)=>records.push({name,passed:equal(actual,expected),actual,expected});
const a=s=>aRun(s,"main","normal","selector"),b=(s,mode="normal")=>bRun(s,"main",mode,"core");
for(const q of fixtures){
 const want=oracle(q);
 for(const [name,run] of [["A",a],["B",b]]){
  const actual=run(programs[name]+main(q));
  check(q.key+" "+name,actual,want);
  wires[name].push(actual.ok&&actual.result.kind==="success"?wire(q,actual):q.key+"|DIAGNOSTIC|"+JSON.stringify(actual));
 }
}
const fixed="fn sample(x:Int){let t=note(\"body\");";
const dec='#{key:"key",id:"id",seen:1,target:2}',payloads={
 "Route.Current":dec,"Route.Ahead":dec,"Route.Busy":'#{key:"key",id:"id",quota:0}',"Route.Empty":'#{key:"key",target:2}',"Fault.Invalid":'#{key:"key",id:"id",seen:1}',"Control.Stop":'#{key:"key",id:"id"}'};
const rawPayloads={"Route.Current":{key:"key",id:"id",seen:"1",target:"2"},"Route.Ahead":{key:"key",id:"id",seen:"1",target:"2"},"Route.Busy":{key:"key",id:"id",quota:"0"},"Route.Empty":{key:"key",target:"2"},"Fault.Invalid":{key:"key",id:"id",seen:"1"},"Control.Stop":{key:"key",id:"id"}};
const value={key:"key",id:"id",seen:"1",target:"2"};
const row=ls=>({labels:[...ls].sort(),tails:[]});
for(let mask=0;mask<64;mask++){
 const tags=labels.filter((_,i)=>mask&(1<<i));
 const body=fixed+tags.reduceRight((r,l,i)=>"if x=="+i+" {raise "+l+"("+payloads[l]+")} else {"+r+"}",dec)+"}";
 for(const x of [0,9]){
  const outcome=x<tags.length?{kind:"outcome",label:tags[x],payload:rawPayloads[tags[x]]}:{kind:"success",value};
  const want={ok:true,result:outcome,row:row(tags),trace:["body","closed"]};
  check("exact row "+mask+" "+x+" A",a(programs.A+body+"fn main(){ensure {sample("+x+")} always {note(\"closed\")}}"),want);
  check("exact row "+mask+" "+x+" B",b(programs.B+body+"fn main(){closeScope(fun(){sample("+x+")},fun(c:Saved){note(\"closed\")})}"),want);
 }
}
const negatives=[
 ["fallible cleanup",'fn main(){closeScope(fun(){'+dec+'},fun(c:Saved)->Unit{raise Control.Stop(#{key:"key",id:"id"})})}',"T_CALLBACK_ROW"],
 ["non-Unit cleanup",'fn main(){closeScope(fun(){'+dec+'},fun(c:Saved){1})}',"I_TYPE"],
 ["wrong payload",'fn main(){raise Route.Busy(#{key:"key",id:"id",quota:"wrong"})}',"I_TYPE"],
 ["unbound row escape",'fn escape<r>() -> Captured[Decision,!{r}]{capture(fun(){'+dec+'})} fn main(){escape()}',"T_ROW_UNBOUND"],
 ["removed ensure form",'fn main(){ensure {'+dec+'} always {unit}}',"P_EXPECT"]
];
for(const [name,src,code] of negatives){const actual=b(programs.B+src);check(name,actual.ok?actual:actual.diagnostic.code,code);}
const strictBusy=fixtures.find(q=>q.strict&&q.snapshots.length===1&&q.key.includes("-busy-none")),success=fixtures.find(q=>q.snapshots.length===1&&q.key.includes("-change-none"));
for(const [mode,q] of [["captureTwice",success],["eagerCapture",strictBusy]]){
 check("mutant "+mode,!equal(b(programs.B+main(q),mode),oracle(q)),true);
}
for(const [name,mutant,q] of [
 ["skip-close",programs.B.replace("let closed=close(saved);","let closed=unit;"),success],
 ["late-close",programs.B.replace("let closed=close(saved);\n resume(saved)","let returned=resume(saved); let closed=close(saved); returned"),strictBusy],
 ["wrong-policy",programs.B.replace('if q.strict {note("outer-revert:"+q.key)}','if !q.strict {note("outer-revert:"+q.key)}'),strictBusy]
]){
 if(mutant===programs.B)throw Error("mutation did not apply");check("mutant "+name,!equal(b(mutant+main(q)),oracle(q)),true);
}
const one=fixed+'raise Route.Busy('+payloads["Route.Busy"]+')} fn main(){closeScope(fun(){sample(0)},fun(c:Saved){note("closed")})}';
const expected={ok:true,result:{kind:"outcome",label:"Route.Busy",payload:rawPayloads["Route.Busy"]},row:row(["Route.Busy"]),trace:["body","closed"]};
// The separate explicit-return callback avoids bottom-only ordinary ambiguity.
const stableOne=one.replace('fn sample(x:Int){','fn sample(x:Int)->Decision{');
check("drop latent baseline",b(programs.B+stableOne),expected);
check("mutant drop latent",!equal(b(programs.B+stableOne,"dropLatent"),expected),true);
const sizes=Object.fromEntries(Object.entries({...programs,...sections}).map(([k,s])=>[k,{bytes:Buffer.byteLength(s),words:s.trim().split(/\s+/).length}]));
const count={};for(const q of fixtures){const r=oracle(q).result.value.report.status;count[r]=(count[r]??0)+1;}
const passed=records.filter(r=>r.passed).length;
console.log(JSON.stringify({passed,total:records.length,fixtures:fixtures.length,count,sizes,wires,records},null,2));if(passed!==records.length)process.exitCode=1;
