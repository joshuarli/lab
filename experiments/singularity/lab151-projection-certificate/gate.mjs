import fs from 'node:fs';import {derive,verifyCertificate,sha,exactIR} from './certificate.mjs';
const read=f=>JSON.parse(fs.readFileSync(f,'utf8')),lines=f=>fs.readFileSync(f,'utf8').trim().split('\n').map(JSON.parse);
const prior='../singularity-lab140-ownership';
const rawRows=lines(prior+'/actual-ir.jsonl'),rawById=new Map(rawRows.map(r=>[r.id,r]));
const sourceRows=[...read(prior+'/corpus-sources.json'),...read(prior+'/owned-fixtures.json')],sourceById=new Map(sourceRows.map(r=>[r.id,r]));
const screen=read(prior+'/materialization-screen.json');
let bad=0;
const certs=[];
for(const row of screen.rows){
 const IR=rawById.get(row.source),source=sourceById.get(row.source);
 if(!IR||!source||sha(IR.raw)!==IR.ir_sha256||sha(source.source)!==source.source_sha256||source.source_sha256!==IR.source_sha256)throw Error('prior source/IR pin');
 const program=exactIR(IR.raw),matches=program.functions.map((f,i)=>[f,i]).filter(([f])=>f.name===row.caller);
 if(matches.length!==1){bad++;console.log('ambiguous caller',row.source,row.caller);continue;}
 const i=matches[0][1],result=derive(IR.raw,source.source,i,row.call_pc);
 if(!result.admitted||!verifyCertificate(IR.raw,source.source,{...IR,caller_index:i,call_pc:row.call_pc,callee_index:Number(program.functions[i].code[row.call_pc].arg)},result.cert)){bad++;console.log('certificate failure',row.source,row.call_pc,result.reason);continue;}
 certs.push({source:row.source,corpus:row.corpus,reference_status:row.reference_status,reference_stdout:source.reference_stdout,reference_error:source.reference_error,screen_callee:row.callee,certificate:result.cert});
}
fs.writeFileSync('prior-certificates.json',JSON.stringify(certs,null,2)+'\n');
const ownedSources=read('fixtures.json'),ownedRef=read('reference.json'),ownedRows=lines('control-ir.jsonl'),controls=[];
for(let i=0;i<ownedRows.length;i++){
 const row=ownedRows[i],source=ownedSources[i],ref=ownedRef[i];
 if(row.id!==source.id||source.source!==ref.source||row.source_sha256!==source.source_sha256||sha(source.source)!==source.source_sha256||sha(row.raw)!==row.ir_sha256)throw Error('owned source/IR identity');
 const p=exactIR(row.raw),accepted=[],refused=[];
 if(p.admitted){
  for(let j=0;j<p.functions.length;j++)for(let pc=0;pc<p.functions[j].code.length;pc++)if(p.functions[j].code[pc].op==='call'){
   const result=derive(row.raw,source.source,j,pc);
   if(result.admitted){if(!verifyCertificate(row.raw,source.source,{...row,caller_index:j,call_pc:pc,callee_index:Number(p.functions[j].code[pc].arg)},result.cert))throw Error('self-binding failed');accepted.push(result.cert);}else refused.push({caller:p.functions[j].name,pc,reason:result.reason});
  }
 }
 const expected=source.projectionExpectation==='admit',match=expected?accepted.length===1:accepted.length===0;
 if(!match){bad++;console.log('control mismatch',source.id,source.projectionExpectation,accepted.length,refused);}
 controls.push({id:source.id,reference:ref.oracle,status:ref.reference_status,stdout:ref.reference_stdout,reference_error:ref.reference_error,compiler_admitted:p.admitted,compiler_reason:p.reason,expected:source.projectionExpectation,accepted,refused,match});
}
fs.writeFileSync('control-certificates.json',JSON.stringify(controls,null,2)+'\n');
// Independently re-audit LAB140 exact function-unit dedup across all unsafe literals.
const groups=new Map();let unsafe=0,occ=0;
for(const row of rawRows){
 const round=JSON.parse(row.raw),exact=exactIR(row.raw);
 for(let i=0;i<round.functions.length;i++){
  const r=round.functions[i],e=exact.functions[i],earlier=round.functions.slice(0,i).map(f=>({name:f.name,params:f.params,return_type:f.return_type}));
  const roundedID=sha(JSON.stringify({fn:r,schemas:round.schemas,earlier})),exactID=sha(JSON.stringify({fn:e,schemas:exact.schemas,earlier}));
  unsafe+=e.code.filter(x=>x.op==='int'&&!Number.isSafeInteger(Number(x.arg))).length;occ++;
  if(!groups.has(roundedID))groups.set(roundedID,new Set());groups.get(roundedID).add(exactID);
 }}
const collisions=[...groups].filter(([,ids])=>ids.size!==1).map(([id,ids])=>({id,exact:[...ids]}));
const reaud={function_occurrences:occ,unsafe_literal_occurrences:unsafe,rounded_units:groups.size,exact_units:[...groups.values()].reduce((n,s)=>n+s.size,0),collisions,bindings:[...groups].map(([old,exact])=>({old,exact:[...exact]}))};
fs.writeFileSync('lossless-reaudit.json',JSON.stringify(reaud,null,2)+'\n');
const result={priorCandidates:screen.rows.length,priorCertified:certs.length,priorSuccessful:certs.filter(r=>r.reference_status==='success').length,priorRuntime:certs.filter(r=>r.reference_status==='runtime').length,ownedControls:controls.length,ownedPositive:controls.filter(c=>c.accepted.length).length,ownedStrictRefusal:controls.filter(c=>!c.accepted.length).length,ownedCompilerRefusal:controls.filter(c=>!c.compiler_admitted).length,unsafeLiteralOccurrences:unsafe,roundedFunctionUnits:reaud.rounded_units,exactFunctionUnits:reaud.exact_units,collisions:collisions.length,failures:bad};
console.log(JSON.stringify(result,null,2));process.exitCode=bad||collisions.length?1:0;
