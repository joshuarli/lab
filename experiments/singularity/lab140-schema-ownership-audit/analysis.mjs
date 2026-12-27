import fs from 'node:fs';import {readCorpus,successors,reachable,union,resultParts,scalar,schema,repeatedSites,sha} from './ir.mjs';

export function fixedLiveness(fn,reach,mutant=''){
 const n=fn.code.length,liveIn=Array.from({length:n},()=>[]),liveOut=Array.from({length:n},()=>[]);
 let changed=true,rounds=0;
 while(changed){changed=false;if(++rounds>n*fn.slots+100)throw Error('liveness did not converge');
 for(let pc=n-1;pc>=0;pc--){if(!reach.has(pc))continue;
  let succ=successors(fn,pc);if(mutant==='one-branch'&&succ.length>1)succ=[succ[0]];
  const out=union(...succ.map(k=>liveIn[k]));
  const row=fn.code[pc];
  let incoming=out.filter(s=>row.op!=='store'||s!==row.arg);
  if(row.op==='load')incoming=union(incoming,[row.arg]);
  if(JSON.stringify(out)!==JSON.stringify(liveOut[pc])||JSON.stringify(incoming)!==JSON.stringify(liveIn[pc])){liveOut[pc]=out;liveIn[pc]=incoming;changed=true;}
 }
 }
 return {liveIn,liveOut,rounds};
}
const S=(kind,outer=[],fields=[],ok=null,err=null)=>({kind,outer,fields,ok,err});
function unknown(unit,kind){
 if(scalar(kind))return S(kind);
 const rp=resultParts(kind);if(rp)return S(kind,[],[],unknown(unit,rp.value),unknown(unit,rp.error));
 const found=schema(unit,kind);
 if(found?.kind==='record')return S(kind,['?'],found.fields.map(f=>scalar(f.kind)?[]:['?']));
 // Unknown nominal tags/errors or leaf values: backing must not certify.
 return S(kind,['?']);
}
function groups(v,omitFields=false){
 if(v===null)return [];
 if(resultParts(v.kind))return [...groups(v.ok,omitFields),...groups(v.err,omitFields)];
 return [v.outer,...(omitFields?[]:v.fields)].filter(x=>x.length);
}
const refs=(v,omitFields=false)=>union(...groups(v,omitFields));
function joinValue(a,b){
 if(a===null)return b;if(b===null)return a;
 if(a.kind!==b.kind)throw Error('typed stack join disagrees: '+a.kind+'/'+b.kind);
 const fields=Array.from({length:Math.max(a.fields.length,b.fields.length)},(_,i)=>union(a.fields[i]||[],b.fields[i]||[]));
 return S(a.kind,union(a.outer,b.outer),fields,joinValue(a.ok,b.ok),joinValue(a.err,b.err));
}
function joinState(a,b){
 if(a===null)return b;if(a.stack.length!==b.stack.length||a.slots.length!==b.slots.length)throw Error('state join depth');
 return {stack:a.stack.map((v,i)=>joinValue(v,b.stack[i])),slots:a.slots.map((v,i)=>joinValue(v,b.slots[i])),escaped:union(a.escaped,b.escaped)};
}
function equivalent(a,b){return JSON.stringify(a)===JSON.stringify(b);}
function origin(pc,cyclic){return (cyclic.has(pc)?'repeat:':'new:')+pc;}
const hasAggregateKind=k=>!scalar(k);

function transfer(unit,pc,original,cyclic){
 const fn=unit.fn,row=fn.code[pc],op=row.op,st={slots:[...original.slots],stack:[...original.stack],escaped:[...original.escaped]},pop=()=>{if(!st.stack.length)throw Error('stack underflow '+unit.fn.name+':'+pc);return st.stack.pop();},take=n=>{if(st.stack.length<n)throw Error('stack underflow take');return st.stack.splice(st.stack.length-n,n);};
 const edges=[],escapes=[];let births=[],events=[];
 const event=(type,vs,selector='all')=>events.push({type,groups:vs.flatMap(v=>selector==='outer'?[v.outer].filter(x=>x.length):groups(v)),operandKinds:vs.map(v=>v.kind)});
 const next=()=>edges.push([pc+1,st]);
 const branch=(target,state)=>edges.push([target,state]);
 const mark=vs=>{const r=union(...vs.map(v=>refs(v)));st.escaped=union(st.escaped,r);escapes.push(...r);};
 const top=()=>st.stack.at(-1);
 switch(op){
 case 'int':st.stack.push(S('Int'));next();break;
 case 'bool':st.stack.push(S('Bool'));next();break;
 case 'bytes':st.stack.push(unknown(unit,'Bytes'));next();break;
 case 'text':st.stack.push(unknown(unit,'Str'));next();break;
 case 'load':st.stack.push(st.slots[row.arg]??unknown(unit,fn.slot_types[row.arg]));next();break;
 case 'store':st.slots[row.arg]=pop();next();break;
 case 'list-build':{take(row.arg);let v=row.arg===0?unknown(unit,'List[Int]'):S('List[Int]',[origin(pc,cyclic)]);births.push({op,roots:v.outer});st.stack.push(v);next();break;}
 case 'record-build':{
  const sc=unit.schemas[row.arg],args=take(sc.fields.length);
  event(op,args);
  const fields=Array.from({length:sc.fields.length},()=>[]);
  for(let i=0;i<args.length;i++)fields[row.data[i]]=refs(args[i]);
  const v=S(sc.name,[origin(pc,cyclic)],fields);
  births.push({op,roots:v.outer});st.stack.push(v);next();break;
 }
 case 'variant-build':{
  const sc=unit.schemas[row.arg],v=sc.variants[row.data[0]],args=take(v.fields.length);
  event(op,args);
  const value=S(sc.name,[origin(pc,cyclic)],args.map(x=>refs(x)));births.push({op,roots:value.outer});st.stack.push(value);next();break;
 }
 case 'record-field':{
  const v=pop(),sc=unit.schemas[row.arg],i=row.data[0],f=sc.fields[i];
  event('record-field-outer',[v],'outer');
  if(hasAggregateKind(f.kind)){const g=v.fields[i]??['?'];events.push({type:'record-field-backing',groups:[g],operandKinds:[f.kind]});}
  const roots=v.fields[i]??['?'];st.stack.push(scalar(f.kind)?S(f.kind):S(f.kind,roots.length?roots:['?']));next();break;
 }
 case 'list-set':{const [v]=take(3);event(op,[v]);st.stack.push(S('List[Int]',union(refs(v),['?'])));next();break;}
 case 'list-concat':{const vs=take(2);event(op,vs);st.stack.push(S('List[Int]',union(...vs.map(x=>refs(x)),['?'])));next();break;}
 case 'list-index':case 'list-index-end':take(2);st.stack.push(S('Int'));next();break;
 case 'list-len':case 'byte-len':pop();st.stack.push(S('Int'));next();break;
 case 'byte-at':take(2);st.stack.push(S('OptionalInt'));next();break;
 case 'range-step':case '+':case '-':case '*':case '/':case '%':take(2);st.stack.push(S('Int'));next();break;
 case '==':case '!=':case '<':case '<=':case '>':case '>=':take(2);st.stack.push(S('Bool'));next();break;
 case 'neg':pop();st.stack.push(S('Int'));next();break;
 case 'not':pop();st.stack.push(S('Bool'));next();break;
 case 'result-ok':case 'result-err':{const v=pop();event(op,[v]);st.stack.push(S(row.kind,[],[],op==='result-ok'?v:null,op==='result-err'?v:null));next();break;}
 case 'result-is-ok':case 'result-is-err':pop();st.stack.push(S('Bool'));next();break;
 case 'result-try':{
  const v=pop();event(op,[v]);
  // Error edge returns the error payload (same concrete identity), not continuation.
  if(v.err)escapes.push(...refs(v.err));
  if(v.ok){st.stack.push(v.ok);next();}
  break;
 }
 case 'call':{
  const callee=unit.earlier[row.arg];if(!callee)throw Error('call target');
  const vs=take(callee.params.length);event('call-argument',vs);mark(vs);
  st.stack.push(unknown(unit,callee.return_type));next();break;
 }
 case 'return':{const v=pop();event('return-forward',[v]);mark([v]);break;}
 case 'jump':branch(pc+row.arg,st);break;
 case 'jump-false-pop':pop();branch(pc+row.arg,st);next();break;
 case 'and-skip':case 'or-skip':{
  const jump={slots:[...st.slots],stack:[...st.stack],escaped:[...st.escaped]};
  branch(pc+row.arg,jump);pop();next();break;
 }
 case 'fallback-skip':{
  pop();const jump={slots:[...st.slots],stack:[...st.stack,S('Int')],escaped:[...st.escaped]};
  branch(pc+row.arg,jump);next();break;
 }
 default:throw Error('unrecognized actual op '+op);
 }
 return {edges,escapes:union(escapes),births,events};
}

function allGroups(state,liveSlots,omit=false){
 const rows=[];
 for(let i=0;i<state.slots.length;i++)if(liveSlots===null||liveSlots.includes(i))for(const group of groups(state.slots[i],omit))rows.push({holder:'slot:'+i,group});
 for(let i=0;i<state.stack.length;i++)for(const group of groups(state.stack[i],omit))rows.push({holder:'stack:'+i,group});
 return rows;
}
function classify(target,holders,priorEscaped,ignoreUnknown=false){
 if(!target.length)return {state:'scalar-only',refs:[],blockers:[]};
 const roots=union(...target);
 if(roots.includes('?'))return {state:'unknown-target',refs:roots,blockers:[]};
 if(roots.some(x=>x.startsWith('repeat:')))return {state:'repeated-origin',refs:roots,blockers:[]};
 if(target.some(g=>g.length!==1))return {state:'ambiguous-origin',refs:roots,blockers:[]};
 if(roots.some(x=>priorEscaped.includes(x)))return {state:'escaped-before',refs:roots,blockers:roots.filter(x=>priorEscaped.includes(x))};
 if(!ignoreUnknown&&holders.some(h=>h.group.includes('?')))return {state:'unknown-other-holder',refs:roots,blockers:holders.filter(h=>h.group.includes('?')).map(h=>h.holder)};
 const blockers=[];for(const r of roots){const hs=holders.filter(h=>h.group.includes(r)).map(h=>h.holder);if(hs.length!==1)blockers.push({root:r,holders:hs});}
 return {state:blockers.length?'shared-or-missing':'single-modeled-holder',refs:roots,blockers};
}
export function analyze(unit,options={}){
 const fn=unit.fn,reach=reachable(fn),cyclic=repeatedSites(fn,reach),live=fixedLiveness(fn,reach,options.livenessMutant||'');
 const states=Array.from({length:fn.code.length},()=>null);
 states[0]={stack:[],slots:fn.slot_types.map((_,i)=>i<fn.params.length?unknown(unit,fn.params[i]):null),escaped:[]};
 const todo=[0];let visits=0,globalEscaped=[];
 while(todo.length){
  const pc=todo.shift(),state=states[pc];if(++visits>100000)throw Error('alias fixed point did not converge');
  const result=transfer(unit,pc,state,cyclic);globalEscaped=union(globalEscaped,result.escapes);
  for(const [dest,next] of result.edges){const merged=joinState(states[dest],next);if(!equivalent(states[dest],merged)){states[dest]=merged;todo.push(dest);}}
 }
 const events=[],births=[],last=[];
 for(const pc of reach){const row=fn.code[pc];if(row.op==='load')last.push({pc,slot:row.arg,kind:fn.slot_types[row.arg],lastRead:!live.liveOut[pc].includes(row.arg)});
  const state=states[pc];if(state===null)continue;
  const result=transfer(unit,pc,state,cyclic);for(const b of result.births)births.push({pc,...b});
  for(const e of result.events){
   let physicalHolders=allGroups(state,options.deadAsPhysical?live.liveOut[pc]:null,options.omitContained===true);
   let demandHolders=allGroups(state,live.liveOut[pc],options.omitContained===true);
   const escaped=options.ignoreEscape?[]:state.escaped;
   const physical=classify(e.groups,physicalHolders,escaped,options.ignoreUnknown===true);
   const demand=classify(e.groups,demandHolders,escaped,options.ignoreUnknown===true);
   events.push({pc,type:e.type,ordinal:events.filter(x=>x.pc===pc&&x.type===e.type).length,operandKinds:e.operandKinds,target:e.groups,physical,demand,escaping:union(...e.groups).filter(r=>globalEscaped.includes(r)),globallyNonEscaping:physical.state==='single-modeled-holder'&&!union(...e.groups).some(r=>globalEscaped.includes(r))});
  }
 }
 return {id:unit.id,name:fn.name,occurrences:unit.occurrences,slots:fn.slots,code:fn.code.length,reach:[...reach].sort((a,b)=>a-b),repeated:[...cyclic].sort((a,b)=>a-b),liveIn:live.liveIn,liveOut:live.liveOut,rounds:live.rounds,visits,aliasReach:states.map((s,pc)=>s===null?null:pc).filter(x=>x!==null),last,events,births,globalEscaped};
}
if(process.argv[1]?.endsWith('analysis.mjs')){
 const corpus=readCorpus(process.argv[2]||'actual-ir.jsonl');
 const rows=corpus.units.map(u=>analyze(u));
 fs.writeFileSync('analysis.jsonl',rows.map(x=>JSON.stringify(x)).join('\n')+'\n');
 console.log(JSON.stringify({programs:corpus.programs,functions:corpus.functions,instructions:corpus.instructions,uniqueFunctions:rows.length,uniqueInstructions:rows.reduce((n,r)=>n+r.code,0),events:rows.reduce((n,r)=>n+r.events.length,0)},null,2));
}
