import fs from 'node:fs';import {readCorpus} from './ir.mjs';
import {analyze} from './analysis.mjs';

// Independent graph route-to-first-use oracle: one query per pc/slot, no transfer-set fixpoint.
function edge(code,pc){
 const x=code[pc];
 if(x.op==='return')return [];
 if(x.op==='jump')return [pc+x.arg];
 if(['jump-false-pop','and-skip','or-skip','fallback-skip'].includes(x.op))return [...new Set([pc+x.arg,pc+1])];
 return [pc+1]; // checked Err implicitly terminates; this is only successful continuation.
}
function readBeforeReplacement(fn,start,slot, witness=false){
 const q=[[start,[]]],seen=new Set();
 while(q.length){const [pc,path]=q.shift();if(seen.has(pc))continue;seen.add(pc);
  const route=[...path,pc],row=fn.code[pc];
  if(row.op==='load'&&row.arg===slot)return witness?route:true;
  if(row.op==='store'&&row.arg===slot)continue;
  for(const dest of edge(fn.code,pc))q.push([dest,route]);
 }
 return witness?null:false;
}
function livenessOracle(unit,cert){
 const fn=unit.fn,bad=[];let queries=0;
 const actual=Array.from({length:fn.code.length},()=>[]);
 const actualOut=Array.from({length:fn.code.length},()=>[]);
 const reachable=new Set(),q=[0];while(q.length){const pc=q.pop();if(reachable.has(pc))continue;reachable.add(pc);q.push(...edge(fn.code,pc));}
 for(const pc of reachable)for(let slot=0;slot<fn.slots;slot++){
  const live=readBeforeReplacement(fn,pc,slot),after=edge(fn.code,pc).some(k=>readBeforeReplacement(fn,k,slot));
  queries+=2;if(live)actual[pc].push(slot);if(after)actualOut[pc].push(slot);
  const a=cert.liveIn[pc].includes(slot),b=cert.liveOut[pc].includes(slot);
  if(a!==live||b!==after){const route=edge(fn.code,pc).map(k=>readBeforeReplacement(fn,k,slot,true)).find(Boolean);bad.push({pc,slot,actualIn:live,actualOut:after,certIn:a,certOut:b,futureUsePath:route??null});}
 }
 return {queries,bad,actualOut,reachable};
}

// Independent bounded dynamic origin route explorer.
// No scalar computation, no executing the VM. Every branch is possible; distinct allocation visits
// allocate distinct tokens. Checked values preserve exact known payload branch where constructed;
// unknown call results branch both. This oracle intentionally does not join abstract states.
const atomic=(type)=>({type,identity:null,items:[],checked:null});
const basic=(kind)=>['Int','Bool','OptionalInt'].includes(kind);
function parts(type){if(!/^Result\[/.test(type))return null;const xs=type.slice(7,-1).split(',');return {ok:xs[0],err:xs[1]||'Error'};}
function uval(unit,type){
 if(basic(type))return atomic(type);
 const p=parts(type);if(p)return {type,identity:null,items:[],checked:{ok:uval(unit,p.ok),err:uval(unit,p.err)}};
 const sc=unit.schemas.find(s=>s.name===type);
 return {type,identity:'?',items:sc?.kind==='record'?sc.fields.map(f=>basic(f.kind)?atomic(f.kind):uval(unit,f.kind)):[],checked:null};
}
function flatten(value){
 if(!value)return [];
 if(value.checked)return [...flatten(value.checked.ok),...flatten(value.checked.err)];
 const inner=value.items.flatMap(flatten);return value.identity===null?inner:[value.identity,...inner];
}
function direct(value){return value.identity===null?[]:[value.identity];}
const alloc=(type,pc,state,items=[])=>({type,identity:'d:'+pc+':'+state.serial++,items,checked:null});
const copy=state=>({pc:state.pc,stack:[...state.stack],slots:[...state.slots],seen:new Map(state.seen),serial:state.serial,escaped:new Set(state.escaped),trace:[...state.trace]});
function physicalHolders(state,live){
 const counts=new Map();
 for(let i=0;i<state.slots.length;i++){if(live&&!live.includes(i))continue;for(const id of flatten(state.slots[i])){if(!counts.has(id))counts.set(id,[]);counts.get(id).push('slot:'+i);}}
 for(let i=0;i<state.stack.length;i++)for(const id of flatten(state.stack[i])){if(!counts.has(id))counts.set(id,[]);counts.get(id).push('stack:'+i);}
 return counts;
}
const originSite=id=>id==='?'?'?':Number(id.split(':')[1]);
function dynamicAudit(unit,cert,actualOut,limits){
 const fn=unit.fn,byEvent=new Map(cert.events.map(e=>[e.pc+'|'+e.type+'|'+e.ordinal,e])),repeated=new Set(cert.repeated);
 const initial={pc:0,stack:[],slots:fn.slot_types.map((t,i)=>i<fn.params.length?uval(unit,fn.params[i]):null),seen:new Map(),serial:0,escaped:new Set(),trace:[]};
 const work=[initial],violations=[],checkedEvents=new Set();let states=0,terminals=0,errEdges=0,cut=0,eventVisits=0,aliasAssertions=0,escapeAssertions=0;
 const site=id=>id==='?'?'?':(repeated.has(originSite(id))?'repeat:':'new:')+originSite(id);
 function markEscape(st,ids,at){
  for(const id of ids){st.escaped.add(id);escapeAssertions++;
   if(!cert.globalEscaped.includes(site(id)))violations.push({type:'escape-underestimate',pc:at,root:site(id),trace:st.trace});
  }
 }
 while(work.length){
  if(states>=limits.states){cut+=work.length;break;}
  const initial=work.pop(),pc=initial.pc,row=fn.code[pc];
  if((initial.seen.get(pc)||0)>=limits.visits){cut++;continue;}
  const st=copy(initial);states++;st.seen.set(pc,(st.seen.get(pc)||0)+1);st.trace.push(pc);
  const before=copy(st),full=physicalHolders(before,null),demand=physicalHolders(before,actualOut[pc]);
  const take=n=>{if(st.stack.length<n)throw Error('oracle stack underflow '+fn.name+':'+pc);return st.stack.splice(st.stack.length-n,n);};
  const pop=()=>take(1)[0];
  function verifyEvent(type,ids){
   eventVisits++;const key=pc+'|'+type+'|0';checkedEvents.add(key);
   const e=byEvent.get(key);
   if(!e){violations.push({type:'missing-static-event',pc,event:type,trace:st.trace});return;}
   for(const id of ids){const r=site(id);if(!e.target.flat().includes(r)&&!e.target.flat().includes('?'))violations.push({type:'provenance-underestimate',pc,event:type,root:r,targets:e.target,trace:st.trace});}
   for(const [kind,holders] of [['physical',full],['demand',demand]]){
    if(e[kind].state!=='single-modeled-holder')continue;
    for(const id of [...new Set(ids)]){aliasAssertions++;
     const hs=holders.get(id)||[];
     if(id==='?'||holders.has('?')||hs.length!==1||before.escaped.has(id))violations.push({type:'false-'+kind,pc,event:type,root:site(id),holders:hs,alreadyEscaped:before.escaped.has(id),trace:st.trace});
    }
   }
  }
  function advance(target,branch=st){branch.pc=target;work.push(branch);}
  const op=row.op;
  if(op==='int'||op==='bool'){st.stack.push(atomic(op==='int'?'Int':'Bool'));advance(pc+1);}
  else if(op==='bytes'||op==='text'){st.stack.push(uval(unit,op==='bytes'?'Bytes':'Str'));advance(pc+1);}
  else if(op==='load'){st.stack.push(st.slots[row.arg]||uval(unit,fn.slot_types[row.arg]));advance(pc+1);}
  else if(op==='store'){st.slots[row.arg]=pop();advance(pc+1);}
  else if(op==='list-build'){take(row.arg);st.stack.push(row.arg===0?uval(unit,'List[Int]'):alloc('List[Int]',pc,st));advance(pc+1);}
  else if(op==='record-build'){
   const sc=unit.schemas[row.arg],inputs=take(sc.fields.length),fields=Array(sc.fields.length);
   verifyEvent(op,inputs.flatMap(flatten));for(let i=0;i<inputs.length;i++)fields[row.data[i]]=inputs[i];
   st.stack.push(alloc(sc.name,pc,st,fields));advance(pc+1);
  }else if(op==='variant-build'){
   const sc=unit.schemas[row.arg],v=sc.variants[row.data[0]],inputs=take(v.fields.length);verifyEvent(op,inputs.flatMap(flatten));
   st.stack.push(alloc(sc.name,pc,st,inputs));advance(pc+1);
  }else if(op==='record-field'){
   const value=pop(),f=unit.schemas[row.arg].fields[row.data[0]],child=value.items[row.data[0]]||uval(unit,f.kind);
   verifyEvent('record-field-outer',direct(value));if(!basic(f.kind))verifyEvent('record-field-backing',flatten(child));
   st.stack.push(child);advance(pc+1);
  }else if(op==='list-set'){
   const [v]=take(3);verifyEvent(op,flatten(v));
   // Actual storage reuse is not asserted. May retain old backing and unknown transformed backing.
   st.stack.push({type:'List[Int]',identity:'?',items:[v],checked:null});advance(pc+1);
  }else if(op==='list-concat'){
   const vs=take(2);verifyEvent(op,vs.flatMap(flatten));
   st.stack.push({type:'List[Int]',identity:'?',items:vs,checked:null});advance(pc+1);
  }else if(['list-index','list-index-end','range-step','+','-','*','/','%'].includes(op)){take(2);st.stack.push(atomic('Int'));advance(pc+1);}
  else if(['==','!=','<','<=','>','>='].includes(op)){take(2);st.stack.push(atomic('Bool'));advance(pc+1);}
  else if(['byte-len','list-len','neg','not'].includes(op)){pop();st.stack.push(atomic(op==='not'?'Bool':'Int'));advance(pc+1);}
  else if(op==='byte-at'){take(2);st.stack.push(atomic('OptionalInt'));advance(pc+1);}
  else if(op==='result-ok'||op==='result-err'){
   const v=pop();verifyEvent(op,flatten(v));st.stack.push({type:row.kind,identity:null,items:[],checked:{ok:op==='result-ok'?v:null,err:op==='result-err'?v:null}});advance(pc+1);
  }else if(op==='result-try'){
   const v=pop();verifyEvent(op,flatten(v));if(v.checked.err){errEdges++;terminals++;markEscape(copy(st),flatten(v.checked.err),pc);}
   if(v.checked.ok){st.stack.push(v.checked.ok);advance(pc+1);}
  }else if(op==='result-is-ok'||op==='result-is-err'){pop();st.stack.push(atomic('Bool'));advance(pc+1);}
  else if(op==='call'){
   const f=unit.earlier[row.arg],inputs=take(f.params.length);verifyEvent('call-argument',inputs.flatMap(flatten));markEscape(st,inputs.flatMap(flatten),pc);st.stack.push(uval(unit,f.return_type));advance(pc+1);
  }else if(op==='return'){const v=pop();verifyEvent('return-forward',flatten(v));markEscape(st,flatten(v),pc);terminals++;}
  else if(op==='jump'){advance(pc+row.arg);}
  else if(op==='jump-false-pop'){pop();const other=copy(st);advance(pc+row.arg,other);advance(pc+1);}
  else if(op==='and-skip'||op==='or-skip'){const jump=copy(st);advance(pc+row.arg,jump);pop();advance(pc+1);}
  else if(op==='fallback-skip'){pop();const jump=copy(st);jump.stack.push(atomic('Int'));advance(pc+row.arg,jump);advance(pc+1);}
  else throw Error('unknown oracle instruction '+op);
 }
 return {states,terminals,errEdges,cut,eventVisits,distinctEvents:checkedEvents.size,aliasAssertions,escapeAssertions,violations};
}
function audit(corpus,certs,mutant=''){
 const rows=[],limits={states:20000,visits:3};
 for(let i=0;i<corpus.units.length;i++){
  const u=corpus.units[i],cert=certs[i],live=livenessOracle(u,cert);
  const dyn=dynamicAudit(u,cert,live.actualOut,limits);
  rows.push({id:u.id,name:u.fn.name,occurrences:u.occurrences,livenessQueries:live.queries,livenessFailures:live.bad,dynamic:dyn});
 }
 const out={units:rows.length,livenessQueries:rows.reduce((n,r)=>n+r.livenessQueries,0),livenessFailures:rows.reduce((n,r)=>n+r.livenessFailures.length,0),dynamicStates:rows.reduce((n,r)=>n+r.dynamic.states,0),dynamicTerminals:rows.reduce((n,r)=>n+r.dynamic.terminals,0),errEdges:rows.reduce((n,r)=>n+r.dynamic.errEdges,0),completeUnits:rows.filter(r=>r.dynamic.cut===0).length,cappedUnits:rows.filter(r=>r.dynamic.cut>0).length,cutRoutes:rows.reduce((n,r)=>n+r.dynamic.cut,0),eventVisits:rows.reduce((n,r)=>n+r.dynamic.eventVisits,0),distinctEventReach:rows.reduce((n,r)=>n+r.dynamic.distinctEvents,0),aliasAssertions:rows.reduce((n,r)=>n+r.dynamic.aliasAssertions,0),escapeAssertions:rows.reduce((n,r)=>n+r.dynamic.escapeAssertions,0),dynamicFailures:rows.reduce((n,r)=>n+r.dynamic.violations.length,0)};
 fs.writeFileSync((mutant?'oracle-'+mutant:'oracle')+'.jsonl',rows.map(r=>JSON.stringify(r)).join('\n')+'\n');
 console.log(JSON.stringify(out,null,2));return {out,rows};
}
const corpus=readCorpus(process.argv[2]||'actual-ir.jsonl'),mutant=process.argv[3]||'';
const certs=mutant?corpus.units.map(u=>analyze(u,mutant==='one-branch'?{livenessMutant:'one-branch'}:mutant==='dead-as-physical'?{deadAsPhysical:true}:mutant==='omit-contained'?{omitContained:true}:{})):fs.readFileSync('analysis.jsonl','utf8').trim().split('\n').map(JSON.parse);
if(mutant==='drop-escape')for(const c of certs)c.globalEscaped=[];
const {out,rows}=audit(corpus,certs,mutant);
if(out.livenessFailures||out.dynamicFailures){
 for(const r of rows.filter(r=>r.livenessFailures.length||r.dynamic.violations.length).slice(0,8))console.log(JSON.stringify({name:r.name,source:r.occurrences[0],liveness:r.livenessFailures[0],dynamic:r.dynamic.violations[0]}));
 process.exitCode=1;
}
