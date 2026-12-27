import {fixtures} from "./fixture-gen.mjs";
import {oracle,wire} from "./oracle.mjs";
import {programs,report,input} from "./planner.mjs";
import {run as v4} from "../patches-lab142/inferred.mjs";
import {run as v3} from "../patches-lab134/inferred.mjs";
import {run as v2} from "../patches-lab124/inferred.mjs";
const norm=x=>Array.isArray(x)?x.map(norm):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;
const eq=(a,b)=>JSON.stringify(norm(a))===JSON.stringify(norm(b));
const graphLabels=["Graph.Cycle","Graph.Duplicate","Graph.DuplicateDep","Graph.Missing","Graph.Negative","Graph.Self"];
const expectedRow={labels:[...graphLabels,"Job.Stop"].sort(),tails:[]};
const rows=[],wireOutputs={S:[],H:[],V2:[]};
function record(name,actual,expected){rows.push({name,passed:eq(actual,expected),actual,expected});}
function rawReference(r,classified){
 if(r.kind==="success")return {ok:true,result:{kind:r.kind,value:r.value},row:expectedRow,trace:r.trace};
 const result={kind:r.kind,label:r.label,payload:r.payload};
 if(classified)result.classification=r.classification;
 return {ok:true,result,row:expectedRow,trace:r.trace};
}
function reportReference(r){
 const result=r.kind==="success"?{kind:"ok",label:"",payload:[],classification:"",decisions:r.value}:
 {kind:"transfer",label:r.label,payload:Array.isArray(r.payload)?r.payload:[r.payload],classification:r.classification,decisions:[]};
 return {ok:true,result:{kind:"success",value:result},row:{labels:[],tails:[]},trace:r.trace};
}
function wireReport(id,r){
 if(!r.ok||r.result.kind!=="success")return id+"|DIAGNOSTIC|"+JSON.stringify(r);
 const v=r.result.value;
 const outcome=v.kind==="ok"?{kind:"success",value:v.decisions,trace:r.trace}:
 {kind:"outcome",label:v.label,payload:v.payload,classification:v.classification,trace:r.trace};
 return wire(id,outcome);
}
for(const f of fixtures){
 const wanted=oracle(f),src=input(f),expected=wire(f.id,wanted);
 for(const [arm,runner] of [["S",v3],["H",v4]]){
  const mode=arm==="S"?"selector":"core";
  const raw=runner(programs[arm]+src,"main","normal",mode);
  record(f.id+" "+arm+" raw",raw,rawReference(wanted,false));
  const reported=runner(programs[arm]+report+input(f,true),"main","normal",mode);
  record(f.id+" "+arm+" explicit report",reported,reportReference(wanted));
  const value=wireReport(f.id,reported);
  wireOutputs[arm].push(value);
  record(f.id+" "+arm+" external wire",value,expected);
 }
 const raw=v2(programs.V2+src);
 record(f.id+" V2 classified raw",raw,rawReference(wanted,true));
 const value=raw.ok?wire(f.id,{...raw.result,trace:raw.trace}):f.id+"|DIAGNOSTIC|"+JSON.stringify(raw);
 wireOutputs.V2.push(value);record(f.id+" V2 external wire",value,expected);
}
// Same exact graph with callback that cannot stop: conditional H vs old H.
const specialized=`
fn currentOnly(j:Job,done:[Text]){raise Job.Current(j.key)}
fn main(){planner(currentOnly,[#{key:"a",needs:empty<Text>,current:0,target:1,hold:false},#{key:"b",needs:["a"],current:0,target:1,hold:false}],false)}
`;
const currentValue=[{key:"a",status:"current",wave:"0"},{key:"b",status:"current",wave:"1"}];
const currentTrace=["visit:a","end:a","visit:b","end:b"];
const exact={ok:true,result:{kind:"success",value:currentValue},row:{labels:graphLabels,tails:[]},trace:currentTrace};
record("conditional callback V4 H",v4(programs.H+specialized,"main","normal","core"),exact);
record("selector callback V3 S",v3(programs.S+specialized),exact);
record("conservative callback V2 H",v2(programs.V2+specialized),{...exact,row:expectedRow});
const counts={};
for(const f of fixtures){const r=oracle(f);const k=r.kind==="success"?"success":r.label;counts[k]=(counts[k]??0)+1;}
const passed=rows.filter(r=>r.passed).length;
console.log(JSON.stringify({passed,total:rows.length,cases:fixtures.length,counts,wireOutputs,records:rows},null,2));
if(passed!==rows.length)process.exitCode=1;
