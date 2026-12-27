import fs from 'node:fs';
import {readCorpus,reachable,successors,sha} from './ir.mjs';
const read=f=>fs.readFileSync(f,'utf8').trim().split('\n').map(JSON.parse);
const corpus=readCorpus('actual-ir.jsonl'),certs=new Map(read('analysis.jsonl').map(x=>[x.id,x])),complete=new Map(read('oracle.jsonl').map(x=>[x.id,x.dynamic.cut===0]));
const byOccurrence=new Map();for(const u of corpus.units)for(const o of u.occurrences)byOccurrence.set(o.source+':'+o.function_index,u);
const sourceStatus=new Map([...JSON.parse(fs.readFileSync('corpus-sources.json')),...JSON.parse(fs.readFileSync('owned-reference/reference.json'))].map(r=>[r.id,r.oracle]));
const scalar=t=>['Int','Bool'].includes(t);
function onlyScalarFieldUses(program,fn,slot){
 const schemaIndex=program.schemas.findIndex(s=>s.name===fn.params[slot]);
 const schema=program.schemas[schemaIndex];
 if(!schema||schema.kind!=='record'||!schema.fields.every(f=>scalar(f.kind)))return null;
 const used=[];const pcs=reachable(fn);const predecessors=new Map([...pcs].map(k=>[k,[]]));for(const k of pcs)for(const next of successors(fn,k))predecessors.get(next)?.push(k);
 for(const pc of pcs){const row=fn.code[pc];if(row.arg!==slot)continue;if(row.op==='store')return null;if(row.op!=='load')continue;
  const next=fn.code[pc+1];if(!next||next.op!=='record-field'||next.arg!==schemaIndex||next.data.length!==1||!scalar(schema.fields[next.data[0]]?.kind)||predecessors.get(pc+1)?.length!==1||predecessors.get(pc+1)[0]!==pc)return null;
  used.push({load:pc,projection:pc+1,field:schema.fields[next.data[0]].name});
 }
 return used.length?{slot,type:schema.name,fields:schema.fields.map(f=>f.name),used}:null;
}
const rows=[];let considered=0,shapeRejected=0,originRejected=0,boundedRejected=0,suffixRejected=0;
for(const row of read('actual-ir.jsonl')){
 if(row.hold)continue;const p=JSON.parse(row.raw),entry=p.functions.length-1,seen=new Set(),pending=[entry];
 while(pending.length){
  const i=pending.pop();if(seen.has(i))continue;seen.add(i);const fn=p.functions[i],u=byOccurrence.get(row.id+':'+i),cert=certs.get(u.id);
  for(const pc of reachable(fn)){
   const ins=fn.code[pc];if(ins.op!=='call')continue;pending.push(ins.arg);
   const callee=p.functions[ins.arg],cu=byOccurrence.get(row.id+':'+ins.arg);const slots=callee.params.map((k,i)=>[k,i]).filter(([k])=>!scalar(k));
   if(!slots.length)continue;considered++;
   const uses=slots.map(([,s])=>onlyScalarFieldUses(p,callee,s));if(uses.some(x=>!x)){shapeRejected++;continue;}
   const event=cert.events.find(e=>e.pc===pc&&e.type==='call-argument');
   if(!event||event.physical.state!=='single-modeled-holder'||event.target.length!==slots.length||event.target.some(g=>g.length!==1||!g[0].startsWith('new:'))){originRejected++;continue;}
   const origins=event.target.map(g=>Number(g[0].split(':')[1]));
   if(new Set(origins).size!==origins.length||origins.some((site,k)=>{const inst=fn.code[site];return inst?.op!=='record-build'||p.schemas[inst.arg]?.name!==slots[k][0];})){originRejected++;continue;}
   // The actual narrow suffix contains only scalar literals/negation and the observed argument record constructors. There is no intermediate use or alternate entrance.
   const first=Math.min(...origins),pcs=reachable(fn),pred=new Map([...pcs].map(k=>[k,[]]));
   for(const k of pcs)for(const dest of successors(fn,k))pred.get(dest)?.push(k);
   let clean=true;
   for(let k=first;k<=pc;k++){
    if(k>first&&(pred.get(k)?.length!==1||pred.get(k)[0]!==k-1))clean=false;
    if(k<pc&&(!['int','bool','neg','record-build'].includes(fn.code[k].op)||(fn.code[k].op==='record-build'&&!origins.includes(k))))clean=false;
   }
   if(!clean){suffixRejected++;continue;}
   if(!complete.get(u.id)||!complete.get(cu.id)){boundedRejected++;continue;}
   rows.push({source:row.id,corpus:row.corpus,reference_status:sourceStatus.get(row.id),caller:fn.name,caller_id:u.id,callee:callee.name,callee_id:cu.id,call_pc:pc,record_arg_origins:origins,parameterUses:uses,qualifyingSuffix:fn.code.slice(first,pc+1).map(k=>k.op),straightlineBeforeCall:[...reachable(fn)].filter(k=>k<pc).every(k=>!['jump','jump-false-pop','and-skip','or-skip','fallback-skip','result-try','return'].includes(fn.code[k].op))});
  }
 }
}
const groups=new Map();for(const row of rows){const key=row.caller_id+':'+row.call_pc+':'+row.callee_id;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(row);}
const bySource={};for(const r of rows){const k=r.corpus+'/'+r.callee;bySource[k]=(bySource[k]||0)+1;}
const result={consideredRecordOrAggregateCallOccurrences:considered,shapeRejected,originRejected,boundedRejected,suffixRejected,qualifyingCallOccurrences:rows.length,qualifyingUniqueCallSites:groups.size,successfulQualifiedSourceOccurrences:rows.filter(r=>r.reference_status==='success').length,successfulStraightlineSourceOccurrences:rows.filter(r=>r.reference_status==='success'&&r.straightlineBeforeCall).length,bySource,calleeIDs:[...new Set(rows.map(r=>r.callee_id))].length,rows};
fs.writeFileSync('materialization-screen.json',JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify({...result,rows:undefined},null,2));
