import {run,analyze} from "../patches-lab166/inferred.mjs";
import {programs,sections,fixtures,labels,entry} from "./model.mjs";
import {oracle,wire} from "./oracle.mjs";
const norm=x=>Array.isArray(x)?x.map(norm):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;
const equal=(a,b)=>JSON.stringify(norm(a))===JSON.stringify(norm(b));
const records=[];function check(name,actual,expected){records.push({name,passed:equal(actual,expected),actual,expected});}
const row=labels=>({labels:[...labels].sort(),tails:[]});
const wires={precise:[],broad:[]};
const counts={};for(const f of fixtures)for(const p of oracle(f).result.value.reports)counts[p.status]=(counts[p.status]??0)+1;
for(const f of fixtures)for(const arm of ["precise","broad"]){
 for(const mode of ["collect","replay"]){
  const result=run(programs[arm]+entry(f,mode),"main","normal","core");
  const ref=oracle(f,mode),expected={ok:true,result:ref.result,row:row(mode==="collect"?[]:labels),trace:ref.trace};
  check(f.id+" "+arm+" "+mode,result,expected);
  if(mode==="collect"){
   const w=result.ok&&result.result.kind==="success"?wire(f.id,result.result.value.reports,result.trace):f.id+"|DIAGNOSTIC|"+JSON.stringify(result);
   wires[arm].push(w);check(f.id+" "+arm+" wire",w,wire(f.id,ref.result.value.reports,ref.trace));
  }
 }
}
const precise=analyze(programs.precise,"normal","core"),broad=analyze(programs.broad,"normal","core");
const families={lookupApi:labels.slice(0,2),readApi:labels.slice(2,4),verifyApi:labels.slice(4,6),planApi:labels.slice(6,8),prepare:labels.slice(0,6),pipeline:labels,optionalLookup:["Catalog.Ambiguous"]};
for(const [name,expected] of Object.entries(families)){
 check("precise row "+name,precise.ok?precise.signatures[name].row:precise,row(expected));
 check("broad row "+name,broad.ok?broad.signatures[name].row:broad,row(name==="optionalLookup"?labels.filter(l=>l!=="Catalog.Missing"):labels));
}
if(precise.ok&&broad.ok){
 const get=x=>x.signatures.batch;
 check("generic capture batch same scheme",get(precise),get(broad));
 check("generic batch outward row empty",get(precise).row,row([]));
 check("generic batch latent matches callback",get(precise).result.includes(get(precise).params[0].slice(get(precise).params[0].indexOf("!")+1)),true);
}else check("both analysis",false,true);
const only=`
fn narrow(f:([Entry],Text)->Entry !{Catalog.Missing,Catalog.Ambiguous},catalog:[Entry],key:Text){f(catalog,key)}
fn main(){narrow(lookupApi,[#{key:"a",revision:1,size:2,digest:"x",readyAfter:0}],"a")}
`;
const a={key:"a",revision:"1",size:"2",digest:"x",readyAfter:"0"};
const expectedLookup={ok:true,result:{kind:"success",value:a},row:row(["Catalog.Missing","Catalog.Ambiguous"]),trace:["lookup:a"]};
check("precise satisfies exact catalog callback bound",run(programs.precise+only),expectedLookup);
const broadBound=run(programs.broad+only);
check("broad rejected by exact catalog callback bound",broadBound.ok?broadBound:broadBound.diagnostic.code,"T_CALLBACK_ROW");
const unreachable=`
fn main(){handle{lookupApi([#{key:"a",revision:1,size:2,digest:"x",readyAfter:0}],"a")}
with{Verify.Size(p)=>{#{key:p.key,revision:0,size:0,digest:"",readyAfter:0}};}}
`;
const preciseArm=run(programs.precise+unreachable),broadArm=run(programs.broad+unreachable);
check("precise refuses unrelated verify handler",preciseArm.ok?preciseArm:preciseArm.diagnostic.code,"T_UNUSED_ARM");
check("broad permits unreachable verify handler with same runtime result",broadArm,{...expectedLookup,row:row(labels.filter(l=>l!=="Verify.Size"))});
const optional='fn main(){optionalLookup(empty<Entry>,"absent")}';
const fallback={ok:true,result:{kind:"success",value:{key:"absent",revision:"0",size:"0",digest:"",readyAfter:"0"}},row:row(["Catalog.Ambiguous"]),trace:["lookup:absent"]};
check("precise missing partial recovery",run(programs.precise+optional),fallback);
check("broad missing partial recovery retains unrelated labels",run(programs.broad+optional),{...fallback,row:row(labels.filter(l=>l!=="Catalog.Missing"))});
for(const [name,src,code] of [
 ["wrong numeric payload",'fn main(){raise Verify.Size(#{key:"a",expected:"wrong",actual:2})}',"I_TYPE"],
 ["wrong digest payload",'fn main(){raise Verify.Digest(#{key:"a",expected:1,actual:"x"})}',"I_TYPE"],
 ["unknown label",'fn main(){raise Read.Unknown(#{key:"a"})}',"T_UNKNOWN_LABEL"],
 ["unsafe capture bound",'fn requireCatalog(c:Captured[Entry,!{Catalog.Missing,Catalog.Ambiguous}]){resume(c)} fn main(){requireCatalog(capture(fun(){readApi(#{key:"a",revision:1,size:1,digest:"x",readyAfter:0},#{key:"a",revision:1,size:1,digest:"x",attempt:0,current:0})}))}',"T_CAPTURE_NARROW"]
]){
 const actual=run(programs.precise+src);check("refusal "+name,actual.ok?actual:actual.diagnostic.code,code);
}
const size=s=>({bytes:s.length,words:s.trim().split(/\s+/).length});
const passed=records.filter(r=>r.passed).length;
console.log(JSON.stringify({passed,total:records.length,batches:fixtures.length,requests:fixtures.reduce((n,f)=>n+f.requests.length,0),counts,wireOutputs:wires,sizes:Object.fromEntries(Object.entries({...programs,...sections}).map(([k,v])=>[k,size(v)])),static:{precise:precise.ok?Object.fromEntries(Object.keys(families).map(k=>[k,precise.signatures[k]])):precise,broad:broad.ok?Object.fromEntries(Object.keys(families).map(k=>[k,broad.signatures[k]])):broad},records},null,2));
if(passed!==records.length)process.exitCode=1;
