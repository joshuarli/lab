import fs from 'node:fs';import crypto from 'node:crypto';
const read=f=>JSON.parse(fs.readFileSync(f,'utf8')),lines=f=>fs.readFileSync(f,'utf8').trim().split('\n').map(JSON.parse),sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const prior='../singularity-lab140-ownership',raw=new Map([...lines(prior+'/actual-ir.jsonl'),...lines('control-ir.jsonl')].map(r=>[r.id,r]));
const certificates=[...read('prior-certificates.json').map(r=>({id:r.source,certificate:r.certificate,reference:r})),...read('control-certificates.json').filter(r=>r.accepted.length).map(r=>({id:r.id,certificate:r.accepted[0],reference:r}))];
const i64min=-9223372036854775808n,i64max=9223372036854775807n;
const checked=n=>{if(n<i64min||n>i64max)throw Error('integer-overflow');return n;};
// Independent replay of a hypothetical logical charge ledger, not evaluation.
// Stop marker represents a possible original fault after charge of that instruction.
function originalPlan(row,c){
 const p=JSON.parse(row.raw,(key,value,context)=>key==='arg'&&typeof value==='number'?context.source:value);
 const first=p.functions[c.caller_index],callee=p.functions[c.callee_index];
 const plan=[];
 for(let pc=c.producer_start;pc<=c.call_pc;pc++)plan.push({role:'caller',pc,...first.code[pc]});
 for(let pc=0;pc<callee.code.length;pc++)plan.push({role:'callee',pc,...callee.code[pc]});
 return plan.map(x=>({role:x.role,pc:x.pc,op:x.op,arg:x.arg,data:x.data,kind:x.kind}));
}
function position(x){return x.role+':'+x.pc+':'+x.op+':'+x.arg+':'+JSON.stringify(x.data)+':'+x.kind;}
function chargedLedger(plan,fuel,stopAt){
 let remaining=fuel;const spent=[];
 for(let pc=0;pc<plan.length;pc++){
  if(remaining===0)return {state:'budget',remaining,next:position(plan[pc]),spent};
  remaining--;spent.push(position(plan[pc]));
  if(pc===stopAt)return {state:'fault',remaining,next:position(plan[pc]),spent};
 }
 return {state:'window-complete',remaining,next:null,spent};
}
export function prefixCheck(row,c){
 const plan=originalPlan(row,c);
 if(plan.length!==c.logical_step_count||sha(JSON.stringify(plan))!==c.logical_steps_sha256)return {pass:false,reason:'ledger-identity',queries:0};
 if(JSON.stringify(plan)!==JSON.stringify(c.logical_steps))return {pass:false,reason:'ledger-order',queries:0};
 let queries=0;
 for(let budget=0;budget<=plan.length+1;budget++)for(let stopAt=-1;stopAt<plan.length;stopAt++){
  queries++;const baseline=chargedLedger(plan,budget,stopAt),candidate=chargedLedger(c.logical_steps,budget,stopAt);
  if(JSON.stringify(baseline)!==JSON.stringify(candidate))return {pass:false,reason:'prefix',budget,stopAt,queries};
 }
 return {pass:true,queries,steps:plan.length};
}
function value(c,arg,name){const item=c.arguments[arg].fields.find(x=>x.field_name===name);if(!item||item.kind!=='Int')throw Error('missing Int observation');return checked(BigInt(item.value));}
function countGrid(c){
 try{
  const am=value(c,0,'major'),ai=value(c,0,'minor'),bm=value(c,1,'major'),bi=value(c,1,'minor');
  const minor=checked(ai+bi),major=checked(checked(am+bm)+minor/1000000000n);
  return {status:'success',stdout:'{"major":'+major+',"minor":'+minor%1000000000n+'}\n'};
 }catch(e){return {status:'runtime',error:e.message};}
}
function ownedOracle(id,c){
 try{
  const x=value(c,0,'x'),y=value(c,0,'y');
  const out=id==='reversed-literal-scalar'?checked(x-y):id==='literal-callee-overflow'?checked(x+y):x;
  return {status:'success',stdout:out+'\n'};
 }catch(e){return {status:'runtime',error:e.message};}
}
if(process.argv[1]?.endsWith('independent-prefix.mjs')){
const budget=[],arithmetic=[],failures=[];
for(const item of certificates){
 const c=item.certificate,row=raw.get(item.id);
 if(!row)throw Error('raw IR missing '+item.id);
 const result=prefixCheck(row,c);budget.push({id:item.id,...result});
 if(!result.pass)failures.push({id:item.id,budget:result});
 const grid=/^schema-count-\d+-\d+$/.test(item.id),owned=!item.id.startsWith('schema-');
 if(grid||owned){
  const expected=grid?countGrid(c):ownedOracle(item.id,c);
  const ref=item.reference,observedStatus=grid?ref.reference_status:ref.reference,stdout=grid?ref.reference_stdout:ref.stdout,error=ref.reference_error;
  const ok=expected.status===observedStatus&&(expected.status==='success'?expected.stdout===stdout:expected.error===error);
  arithmetic.push({id:item.id,expected,observed:{status:observedStatus,stdout,error},ok});
  if(!ok)failures.push({id:item.id,arithmetic:expected,observed:{observedStatus,stdout,error}});
 }
}
fs.writeFileSync('budget-prefix.json',JSON.stringify(budget,null,2)+'\n');fs.writeFileSync('bigint-observations.json',JSON.stringify(arithmetic,null,2)+'\n');
const outcomes={certificates:certificates.length,prefixQueries:budget.reduce((n,x)=>n+x.queries,0),logicalSteps:budget.reduce((n,x)=>n+x.steps,0),budgetControlsFailed:budget.filter(x=>!x.pass).length,arithmeticRows:arithmetic.length,arithmeticSuccess:arithmetic.filter(x=>x.expected.status==='success').length,arithmeticRuntime:arithmetic.filter(x=>x.expected.status==='runtime').length,arithmeticFailures:arithmetic.filter(x=>!x.ok).length,failures:failures.length};
console.log(JSON.stringify(outcomes,null,2));if(failures.length){console.log(JSON.stringify(failures.slice(0,10),null,2));process.exitCode=1;}

}
