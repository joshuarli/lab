import fs from 'node:fs';import crypto from 'node:crypto';
export const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
export function readCorpus(file){
 const all=fs.readFileSync(file,'utf8').trim().split('\n').map(JSON.parse);
 const units=new Map();let functions=0,instructions=0;
 for(const row of all){if(row.hold)continue;if(sha(row.raw)!==row.ir_sha256)throw Error('IR digest mismatch');const p=JSON.parse(row.raw);if(!p.admitted)continue;
 for(let i=0;i<p.functions.length;i++){
  const fn=p.functions[i], earlier=p.functions.slice(0,i).map(f=>({name:f.name,params:f.params,return_type:f.return_type}));
  const exact={fn,schemas:p.schemas,earlier};const id=sha(JSON.stringify(exact));
  if(!units.has(id))units.set(id,{id,...exact,occurrences:[]});
  units.get(id).occurrences.push({source:row.id,corpus:row.corpus,function_index:i});functions++;instructions+=fn.code.length;
 }}
 return {programs:all.length,functions,instructions,units:[...units.values()]};
}
export function successors(fn,pc){
 const row=fn.code[pc];let result;
 switch(row.op){
 case 'return':result=[];break;
 case 'jump':result=[pc+row.arg];break;
 case 'jump-false-pop':case 'and-skip':case 'or-skip':case 'fallback-skip':result=[pc+1,pc+row.arg];break;
 // Result Err exits the frame; only successful continuation has local slot demand.
 case 'result-try':result=[pc+1];break;
 default:result=[pc+1];
 }
 if(result.some(x=>x<0||x>=fn.code.length))throw Error('invalid CFG in actual compiler output '+fn.name+':'+pc);
 return [...new Set(result)];
}
export function reachable(fn){
 const seen=new Set(),pending=[0];for(let i=0;i<pending.length;i++){const pc=pending[i];if(seen.has(pc))continue;seen.add(pc);pending.push(...successors(fn,pc));}return seen;
}
export const union=(...xs)=>[...new Set(xs.flat())].sort((a,b)=>typeof a==='number'?a-b:String(a).localeCompare(String(b)));
export const resultParts=kind=>kind.startsWith('Result[')&&kind.endsWith(']')?{value:kind.slice(7,-1).split(',')[0],error:kind.slice(7,-1).split(',')[1]||'Error'}:null;
export const scalar=kind=>['Int','Bool','OptionalInt'].includes(kind);
export function schema(unit,kind){return unit.schemas.find(s=>s.name===kind);}
export function repeatedSites(fn,reach){
 const cyclic=new Set();for(const root of reach){const todo=successors(fn,root).slice(),seen=new Set();while(todo.length){const pc=todo.pop();if(pc===root){cyclic.add(root);break;}if(seen.has(pc))continue;seen.add(pc);todo.push(...successors(fn,pc));}}
 return cyclic;
}
