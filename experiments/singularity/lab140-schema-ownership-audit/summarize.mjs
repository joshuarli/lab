import fs from 'node:fs';
import {readCorpus,reachable} from './ir.mjs';
const read=f=>fs.readFileSync(f,'utf8').trim().split('\n').map(JSON.parse);
const corpus=readCorpus('actual-ir.jsonl'),certs=read('analysis.jsonl'),checks=read('oracle.jsonl');
const byCheck=new Map(checks.map(x=>[x.id,x.dynamic]));
const entryReach=new Set();
for(const row of read('actual-ir.jsonl')){if(row.hold)continue;const p=JSON.parse(row.raw),seen=new Set(),pending=[p.functions.length-1];
 while(pending.length){const i=pending.pop();if(seen.has(i))continue;seen.add(i);entryReach.add(row.id+':'+i);const fn=p.functions[i];for(const pc of reachable(fn)){const op=fn.code[pc];if(op.op==='call')pending.push(op.arg);}}
}
const incr=(obj,k,n=1)=>obj[k]=(obj[k]||0)+n;
function summarize(rows){
 const counts={uniqueFunctions:rows.length,occurrences:0,staticLoads:0,lastReads:0,aggregateLoads:0,aggregateLastReads:0,events:0,physical:{},demand:{},types:{},births:{},lifetimeEscapingEvents:0,physicalSingleNoEscape:0,demandSingleNoEscape:0,physicalSingleEscapes:0,demandSingleEscapes:0,demandOnly:0,callEscapeEvents:0,terminalForwardEvents:0,checkedTryEvents:0};
 for(const r of rows){
  counts.occurrences+=r.occurrences.length;
  for(const l of r.last){counts.staticLoads++;if(l.lastRead)counts.lastReads++;if(!['Int','Bool','OptionalInt'].includes(l.kind)){counts.aggregateLoads++;if(l.lastRead)counts.aggregateLastReads++;}}
  for(const b of r.births){if(!counts.births[b.op])counts.births[b.op]={sites:0,known:0,repeated:0,unknown:0};const o=counts.births[b.op];o.sites++;if(b.roots.includes('?'))o.unknown++;else if(b.roots.some(x=>x.startsWith('repeat:')))o.repeated++;else o.known++;}
  for(const e of r.events){
   counts.events++;incr(counts.physical,e.physical.state);incr(counts.demand,e.demand.state);
   const single=e.physical.state==='single-modeled-holder',dem=e.demand.state==='single-modeled-holder',escape=e.escaping.length>0;
   if(!counts.types[e.type])counts.types[e.type]={sites:0,physical:{},demand:{},physicalNoEscape:0,demandNoEscape:0,demandOnly:0,escape:0};const t=counts.types[e.type];
   t.sites++;incr(t.physical,e.physical.state);incr(t.demand,e.demand.state);
   if(escape){counts.lifetimeEscapingEvents++;t.escape++;}
   if(single&&!escape){counts.physicalSingleNoEscape++;t.physicalNoEscape++;}
   if(dem&&!escape){counts.demandSingleNoEscape++;t.demandNoEscape++;}
   if(single&&escape)counts.physicalSingleEscapes++;if(dem&&escape)counts.demandSingleEscapes++;
   if(dem&&!single){counts.demandOnly++;t.demandOnly++;}
   if(e.type==='call-argument'&&e.target.length)counts.callEscapeEvents++;
   if(e.type==='return-forward'&&e.target.length)counts.terminalForwardEvents++;
   if(e.type==='result-try')counts.checkedTryEvents++;
  }
 }
 return counts;
}
const entry=certs.filter(c=>c.occurrences.some(x=>entryReach.has(x.source+':'+x.function_index)));
const complete=certs.filter(c=>byCheck.get(c.id).cut===0);
const entryComplete=entry.filter(c=>byCheck.get(c.id).cut===0);
const capped=certs.filter(c=>byCheck.get(c.id).cut>0);
const full={all:summarize(certs),staticEntryReachable:summarize(entry),entryReachableCompleteOracle:summarize(entryComplete),allCompleteOracle:summarize(complete),capped:summarize(capped),actualEntryReachableOccurrences:entryReach.size};
fs.writeFileSync('summary.json',JSON.stringify(full,null,2)+'\n');
const examples=[];
for(const r of certs){
 const examplesHere=r.events.filter(e=>e.target.length&&(['owned-retained-list','owned-dead-list','owned-fresh-list','owned-record-retained','owned-record-projection','owned-branch-live','owned-branch-dead','owned-loop-repeated','owned-checked-err','owned-call-escape','schema-mixed-alias','shuf-record-field-alias','tar-tandem-first-invalid'].some(name=>r.occurrences.some(x=>x.source===name))));
 if(examplesHere.length)examples.push({name:r.name,id:r.id,source:r.occurrences.filter(x=>x.source.startsWith('owned-')||['schema-mixed-alias','shuf-record-field-alias','tar-tandem-first-invalid'].includes(x.source)),oracleComplete:byCheck.get(r.id).cut===0,events:examplesHere});
}
fs.writeFileSync('counterexamples.json',JSON.stringify(examples,null,2)+'\n');
const abbreviated=Object.fromEntries(Object.entries(full).filter(([,x])=>typeof x==='object').map(([k,v])=>[k,{...v,types:undefined,births:v.births}]));
console.log(JSON.stringify(abbreviated,null,2));
