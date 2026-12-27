import fs from 'node:fs';import {derive,verifyCertificate,exactIR,sha} from './certificate.mjs';import {prefixCheck} from './independent-prefix.mjs';
const read=f=>JSON.parse(fs.readFileSync(f,'utf8')),lines=f=>fs.readFileSync(f,'utf8').trim().split('\n').map(JSON.parse),prior='../singularity-lab140-ownership';
const raw=new Map([...lines(prior+'/actual-ir.jsonl'),...lines('control-ir.jsonl')].map(r=>[r.id,r]));
const sources=new Map([...read(prior+'/corpus-sources.json'),...read(prior+'/owned-fixtures.json'),...read('fixtures.json')].map(r=>[r.id,r]));
const certRows=[...read('prior-certificates.json').map(r=>({id:r.source,c:r.certificate})),...read('control-certificates.json').filter(r=>r.accepted.length).map(r=>({id:r.id,c:r.accepted[0]}))];
function get(id,pos=0){const item=certRows.filter(r=>r.id===id)[pos];if(!item)throw Error('missing cert '+id);const c=item.c;return {id,c,raw:raw.get(id).raw,source:sources.get(id).source,expected:{source_sha256:c.source_sha256,ir_sha256:c.raw_ir_sha256,caller_index:c.caller_index,call_pc:c.call_pc,callee_index:c.callee_index}};}
const count=get('schema-count-2-1'),high=get('schema-count-7-0'),owner=get('schema-same-shape-context'),ownerSecond=get('schema-same-shape-context',1),small=get('reversed-literal-scalar');
for(const x of [count,high,owner,ownerSecond,small])if(!verifyCertificate(x.raw,x.source,x.expected,x.c))throw Error('positive baseline '+x.id);
const receipts=[];let failures=0;
function serialize(program){return JSON.stringify(program,(k,v)=>k==='arg'&&typeof v==='string'?JSON.rawJSON(v):v)+'\n';}
function structural(id,base,mutate,expectedReason=null){
 const p=exactIR(base.raw),site={caller:base.c.caller_index,pc:base.c.call_pc};mutate(p,site);
 const altered=serialize(p),derived=derive(altered,base.source,site.caller,site.pc),bound=verifyCertificate(altered,base.source,base.expected,derived.admitted?derived.cert:base.c);
 const pass=!derived.admitted&&!bound&&(!expectedReason||derived.reason===expectedReason);
 receipts.push({id,kind:'mutated-IR-structural-check-only',source:base.id,altered_sha256:sha(altered),result:derived.admitted?'admitted':derived.reason,externalBound:bound,pass});
 if(!pass)failures++;
}
function external(id,base,alteredRaw,alteredSource,site=base.expected){
 const next=derive(alteredRaw,alteredSource,site.caller_index,site.call_pc);
 const bound=verifyCertificate(alteredRaw,alteredSource,base.expected,next.admitted?next.cert:base.c),pass=!bound;
 receipts.push({id,kind:'external-trusted-identity-check-only',source:base.id,internallyCoherent:next.admitted,reason:next.admitted?null:next.reason,externalBound:bound,pass});if(!pass)failures++;
}
function staleCert(id,base,mutate,checkPrefix=false){
 const c=structuredClone(base.c);mutate(c);
 const accepted=verifyCertificate(base.raw,base.source,base.expected,c);
 const prefix=checkPrefix?prefixCheck({raw:base.raw},c):null,pass=!accepted&&(!prefix||!prefix.pass);
 receipts.push({id,kind:'forged-certificate-check-only',source:base.id,externalBound:accepted,prefix,pass});if(!pass)failures++;
}
function cloneInstruction(op,arg='0',data=[],kind=''){return {op,arg,data,kind};}
structural('wrong-same-shape-producer-owner',owner,p=>{p.functions[owner.c.caller_index].code[owner.c.arguments[0].build_pc].arg='1';},'record-producer-owner');
structural('wrong-same-shape-projection-owner',owner,p=>{p.functions[owner.c.callee_index].code[owner.c.projection_observations[0].projection_pc].arg='1';},'parameter-not-exclusive-projection');
structural('wrong-record-field-permutation',count,p=>{p.functions[count.c.caller_index].code[count.c.arguments[0].build_pc].data.reverse();},'source-literal-identity-ambiguous');
structural('duplicate-record-field-index',count,p=>{p.functions[count.c.caller_index].code[count.c.arguments[0].build_pc].data=[0,0];},'record-permutation');
structural('wrong-i64-lexeme-same-js-rounded',high,p=>{const f=high.c.arguments.flatMap(a=>a.fields).find(a=>a.raw_literal==='9223372036854775807');p.functions[high.c.caller_index].code[f.producer_start].arg='9223372036854775806';},'source-literal-identity-ambiguous');
structural('wrong-literal-producer-type',count,p=>{const f=count.c.arguments[0].fields[0];p.functions[count.c.caller_index].code[f.producer_start]=cloneInstruction('bool','1');},'nonliteral-or-wrong-type-producer');
structural('wrong-callee-call-site',owner,p=>{p.functions[owner.c.caller_index].code[owner.c.call_pc].arg=String(ownerSecond.c.callee_index);},'record-producer-owner');
structural('wrong-concrete-callee-signature',owner,p=>{p.functions[owner.c.callee_index].params[0]='Beta';p.functions[owner.c.callee_index].slot_types[0]='Beta';},'parameter-not-exclusive-projection');
structural('wrong-field-index-json-type',owner,p=>{p.functions[owner.c.callee_index].code[owner.c.projection_observations[0].projection_pc].data=['0'];},'parameter-not-exclusive-projection');
structural('intermediate-producer-use',count,(p,site)=>{p.functions[site.caller].code.splice(site.pc,0,cloneInstruction('load','0'));site.pc++;},'record-producer-owner');
structural('alternate-entry-inside-second-call-window',ownerSecond,(p,site)=>{p.functions[site.caller].code[0]=cloneInstruction('jump-false-pop',String(ownerSecond.c.producer_start+1));},'producer-alternate-entry');
structural('alternate-callee-projection-predecessor',count,p=>{const f=p.functions[count.c.callee_index];const projection=count.c.projection_observations[0].projection_pc;const at=projection+2;f.code[at]=cloneInstruction('jump-false-pop',String(projection-at));},'parameter-not-exclusive-projection');
structural('loop-backedge-repeats-literal-call',ownerSecond,(p,site)=>{const fn=p.functions[site.caller],last=fn.code.length-1;fn.code[last]=cloneInstruction('jump',String(-last));},'repeated-producer-site');
structural('opaque-checked-callee-step',count,p=>{const fn=p.functions[count.c.callee_index],at=fn.code.findIndex(x=>x.op==='+');fn.code[at]=cloneInstruction('result-try');},'non-straightline-or-opaque-callee');
const stringArg=count.raw.replace(/"arg":(-?\d+)/,'"arg":"$1"');
const parsed=derive(stringArg,count.source,count.c.caller_index,count.c.call_pc);receipts.push({id:'non-number-json-arg',kind:'mutated-IR-structural-check-only',source:count.id,result:parsed.reason,pass:!parsed.admitted&&parsed.reason==='check:non-number arg field'});if(parsed.admitted||parsed.reason!=='check:non-number arg field')failures++;
// Internally coherent forged source/callee body must NOT pass original external identity.
{const p=exactIR(count.raw),f=p.functions[count.c.callee_index],pc=f.code.findIndex(x=>x.op==='+');f.code[pc].op='-';external('coherently-recertified-altered-callee-body',count,serialize(p),count.source);}
external('coherently-recertified-altered-source-body',small,small.raw,small.source.replace('p.x - p.y','p.x + p.y'));
external('same-js-rounded-change-trusted-raw',high,high.raw.replace('9223372036854775807','9223372036854775806'),high.source);
const wrongSite={...owner.expected,call_pc:ownerSecond.c.call_pc,callee_index:ownerSecond.c.callee_index};const wrongSiteAccepted=verifyCertificate(owner.raw,owner.source,owner.expected,ownerSecond.c);receipts.push({id:'otherwise-valid-certificate-for-other-site-in-same-program',kind:'trusted-site-anchor',source:owner.id,externalBound:wrongSiteAccepted,pass:!wrongSiteAccepted,otherSite:wrongSite.call_pc});if(wrongSiteAccepted)failures++;
for(const [id,key] of [['forged-schema-table','schema_table_sha256'],['forged-caller-source-span','caller_source_span'],['forged-callee-signature','callee_signature_sha256'],['forged-callee-source-body','callee_source_body_sha256'],['forged-callee-IR-body','callee_body_ir_sha256']])staleCert(id,count,c=>{c[key]=typeof c[key]==='string'?'0'.repeat(64):[0,1];});
for(const id of ['drop-record-build','drop-direct-call','drop-terminal-return','swap-first-record-producers','swap-callee-load-projection','round-i64-literal']){
 const base=id==='round-i64-literal'?high:count;
 staleCert(id,base,c=>{
   const s=c.logical_steps;
   if(id==='drop-record-build')s.splice(s.findIndex(x=>x.op==='record-build'),1);
   if(id==='drop-direct-call')s.splice(s.findIndex(x=>x.op==='call'),1);
   if(id==='drop-terminal-return')s.splice(s.findIndex(x=>x.role==='callee'&&x.op==='return'),1);
   if(id==='swap-first-record-producers')[s[0],s[1]]=[s[1],s[0]];
   if(id==='swap-callee-load-projection'){const i=s.findIndex(x=>x.role==='callee'&&x.op==='load');[s[i],s[i+1]]=[s[i+1],s[i]];}
   if(id==='round-i64-literal'){const step=s.find(x=>x.arg==='9223372036854775807');step.arg=String(Number(step.arg));}
   c.logical_step_count=s.length;c.logical_steps_sha256=sha(JSON.stringify(s));
 },true);
}
fs.writeFileSync('forged-controls.json',JSON.stringify(receipts,null,2)+'\n');
console.log(JSON.stringify({checks:receipts.length,passed:receipts.filter(r=>r.pass).length,structural:receipts.filter(r=>r.kind==='mutated-IR-structural-check-only').length,external:receipts.filter(r=>r.kind==='external-trusted-identity-check-only'||r.kind==='trusted-site-anchor').length,forgedCertificates:receipts.filter(r=>r.kind==='forged-certificate-check-only').length,prefixSensitivity:receipts.filter(r=>r.prefix).length,failures},null,2));
for(const r of receipts.filter(r=>!r.pass))console.log(JSON.stringify(r));
process.exitCode=failures?1:0;
