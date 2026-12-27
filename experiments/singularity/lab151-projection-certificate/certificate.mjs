import crypto from 'node:crypto';
export const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const hash=x=>sha(JSON.stringify(x));
const min=-9223372036854775808n,max=9223372036854775807n;
const scalar=k=>k==='Int'||k==='Bool';
function integer(s){if(!/^-?(0|[1-9][0-9]*)$/.test(s))throw Error('noncanonical integer');const n=BigInt(s);if(n<min||n>max)throw Error('i64 literal out of range');return n;}
function ix(s){const n=integer(s);if(n>BigInt(Number.MAX_SAFE_INTEGER)||n<BigInt(Number.MIN_SAFE_INTEGER))throw Error('structural index is unsafe');return Number(n);}
export function exactIR(raw){
 return JSON.parse(raw,(key,value,c)=>{if(key==='arg'){if(typeof value!=='number')throw Error('non-number arg field');if(typeof c?.source!=='string')throw Error('lossless JSON number lexeme unavailable');integer(c.source);return c.source;}if(typeof value!=='number')return value;if(!Number.isSafeInteger(value))throw Error('unsafe structural numeric field');return value;});
}
function structure(fn){
 const n=fn.code.length,pred=Array.from({length:n},()=>[]),reach=new Set(),q=[0];
 const next=pc=>{const row=fn.code[pc];if(!row)throw Error('pc range');if(row.op==='return')return [];
 if(row.op==='jump')return [pc+ix(row.arg)];if(['jump-false-pop','and-skip','or-skip','fallback-skip'].includes(row.op))return [...new Set([pc+1,pc+ix(row.arg)])];return [pc+1];};
 while(q.length){const pc=q.pop();if(reach.has(pc))continue;reach.add(pc);for(const dest of next(pc)){if(dest<0||dest>=n)throw Error('bad edge');pred[dest].push(pc);q.push(dest);}}
 return {reach,pred};
}
// Source-byte declaration binding only; masked comments and double-quoted strings
// keep offsets. Deliberately refuse ambiguity, do not implement a second parser.
function mask(source){
 const chars=source.split('');let i=0;
 while(i<source.length){if(source[i]==='#'){while(i<source.length&&source[i]!=='\n')chars[i++]=' ';continue;}
 if(source[i]==='"'){chars[i++]=' ';let closed=false;while(i<source.length){const c=source[i];chars[i++]=' ';if(c==='\\'&&i<source.length){chars[i++]=' ';continue;}if(c==='"'){closed=true;break;}}if(!closed)throw Error('unclosed source string');continue;}i++;}
 return chars.join('');
}
const esc=x=>x.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
const span=(source,start,end)=>[Buffer.byteLength(source.slice(0,start)),Buffer.byteLength(source.slice(0,end))];
function declaration(source,name){
 const masked=mask(source),re=new RegExp('\\bpure\\s+'+esc(name)+'\\s*\\(','g'),matches=[...masked.matchAll(re)];
 if(matches.length!==1)throw Error('ambiguous source declaration');
 const m=matches[0],start=m.index,brace=masked.indexOf('{',start+m[0].length);
 if(brace<0)throw Error('missing function body');let depth=0,end=-1;
 for(let i=brace;i<masked.length;i++){if(masked[i]==='{')depth++;else if(masked[i]==='}'&&!--depth){end=i+1;break;}}
 if(end<0)throw Error('unclosed body');
 return {start,end,bodyStart:brace,source_sha:sha(source.slice(start,end)),body_sha:sha(source.slice(brace,end)),source_span:span(source,start,end),body_span:span(source,brace,end),body:source.slice(brace,end)};
}
function sourceLiteralCalls(source,caller,callee){
 const body=source.slice(caller.bodyStart,caller.end),masked=mask(body),re=new RegExp('\\b'+esc(callee)+'\\s*\\(','g'),rows=[];
 for(const match of masked.matchAll(re)){
  let p=match.index+match[0].length;
  const skip=()=>{while(/\s/.test(body[p]||' ')&&p<body.length)p++;};
  const args=[];let ok=true;
  skip();
  if(body[p]!=='{')continue;
  while(ok&&body[p]==='{'){
   p++;skip();const fields=[];let seen=new Set();
   while(ok){
    const name=/^[a-z_][a-zA-Z0-9_]*/.exec(body.slice(p))?.[0];if(!name||seen.has(name)){ok=false;break;}seen.add(name);p+=name.length;skip();if(body[p++]!==':'){ok=false;break;}skip();
    const start=p,lex=/^(?:true\b|false\b|-?(?:0|[1-9][0-9]*))/.exec(body.slice(p))?.[0];if(!lex){ok=false;break;}p+=lex.length;skip();
    const kind=lex==='true'||lex==='false'?'Bool':'Int';
    let value;if(kind==='Bool')value=lex==='true';else try{value=integer(lex).toString()}catch{ok=false;break;}
    fields.push({name,kind,lexeme:lex,value,source_span:span(source,caller.bodyStart+start,caller.bodyStart+start+lex.length)});
    if(body[p]==='}'){p++;break;}if(body[p++]!==','){ok=false;break;}skip();
   }
   if(!ok)break;args.push(fields);skip();if(body[p]===')'){p++;break;}if(body[p++]!==','){ok=false;break;}skip();
  }
  if(ok&&args.length&&body[p-1]===')')rows.push({call_span:span(source,caller.bodyStart+match.index,caller.bodyStart+p),args});
 }
 return rows;
}
function scalarSchema(p,index){
 if(index<0||index>=p.schemas.length)return null;const s=p.schemas[index];
 if(s.kind!=='record'||!s.fields.length||s.variants.length||!s.fields.every(f=>scalar(f.kind))||new Set(s.fields.map(f=>f.name)).size!==s.fields.length)return null;
 return s;
}
function scalarSchemaFor(p,name){const matches=p.schemas.map((s,i)=>[s,i]).filter(([s])=>s.name===name);if(matches.length!==1)return -1;return scalarSchema(p,matches[0][1])?matches[0][1]:-1;}
function instruction(fn,pc,role){const row=fn.code[pc];if(!row)throw Error('logical pc missing');return {role,pc,op:row.op,arg:row.arg,data:row.data,kind:row.kind};}
function exactSignature(fn){return {name:fn.name,params:fn.params,return_type:fn.return_type,slots:fn.slots,slot_types:fn.slot_types};}
const fail=reason=>({admitted:false,reason});
export function derive(raw,source,callerIndex,callPC){
 try{
  const p=exactIR(raw);if(!p.admitted||!Number.isSafeInteger(callerIndex)||!Number.isSafeInteger(callPC)||callerIndex<0||callerIndex>=p.functions.length)return fail('program-admission');
  const fn=p.functions[callerIndex],call=fn.code[callPC];if(!call||call.op!=='call')return fail('call-site');
  const calleeIndex=ix(call.arg);if(calleeIndex<0||calleeIndex>=callerIndex)return fail('callee-index');
  const callee=p.functions[calleeIndex],cfg=structure(fn),ccfg=structure(callee);
  if(!cfg.reach.has(callPC)||ccfg.reach.size!==callee.code.length)return fail('reachability');
  if(new Set(p.schemas.map(s=>s.name)).size!==p.schemas.length)return fail('ambiguous-schema-table');
  if(!callee.params.length||callee.params.some(t=>scalarSchemaFor(p,t)<0))return fail('parameter-schema');
  if(!scalar(callee.return_type)&&scalarSchemaFor(p,callee.return_type)<0)return fail('callee-return-schema');
  if(callee.slot_types.length!==callee.slots||callee.params.some((k,i)=>callee.slot_types[i]!==k)||callee.slot_types.slice(callee.params.length).some(k=>!scalar(k)))return fail('callee-slot-shape');
  const uses=[];const allowed=new Set(['int','bool','load','store','record-field','record-build','+','-','*','/','%','==','!=','<','<=','>','>=','neg','not','return']);
  for(let pc=0;pc<callee.code.length;pc++){
   const op=callee.code[pc],arg=op.op==='int'?null:ix(op.arg);
   if(!allowed.has(op.op))return fail('non-straightline-or-opaque-callee');
   if(op.op==='return'&&pc!==callee.code.length-1)return fail('multiple-return');
   if(op.op==='store'&&(arg<callee.params.length||arg>=callee.slots))return fail('parameter-store');
   if(op.op==='load'){
    if(arg<0||arg>=callee.slots)return fail('callee-slot-index');
    if(arg<callee.params.length){
     const idx=scalarSchemaFor(p,callee.params[arg]),sc=p.schemas[idx],next=callee.code[pc+1];
     if(!next||next.op!=='record-field'||ix(next.arg)!==idx||next.data.length!==1||!Number.isSafeInteger(next.data[0])||next.data[0]<0||next.data[0]>=sc.fields.length||ccfg.pred[pc+1].length!==1||ccfg.pred[pc+1][0]!==pc)return fail('parameter-not-exclusive-projection');
     uses.push({slot:arg,owner:idx,owner_name:sc.name,load_pc:pc,projection_pc:pc+1,field:next.data[0],field_name:sc.fields[next.data[0]].name,field_kind:sc.fields[next.data[0]].kind});
    }
   }
   if(op.op==='record-field'){
    const preceding=callee.code[pc-1];if(!preceding||preceding.op!=='load'||ix(preceding.arg)>=callee.params.length||!uses.some(u=>u.projection_pc===pc))return fail('non-parameter-projection');
   }
   if(op.op==='record-build'){
    const sc=scalarSchema(p,arg);if(!sc||sc.name!==callee.return_type||callee.code[pc+1]?.op!=='return'||op.data.length!==sc.fields.length||new Set(op.data).size!==sc.fields.length||op.data.some(k=>!Number.isSafeInteger(k)||k<0||k>=sc.fields.length))return fail('callee-materialization');
   }
  }
  if(callee.code.at(-1)?.op!=='return'||callee.params.some((_,i)=>!uses.some(u=>u.slot===i)))return fail('missing-parameter-demand');
  // Walk literal producers backward, so each record value is created once and passed directly.
  let pc=callPC-1;const reverse=[];
  for(let slot=callee.params.length-1;slot>=0;slot--){
   const idx=scalarSchemaFor(p,callee.params[slot]),sc=p.schemas[idx],row=fn.code[pc];
   if(!row||row.op!=='record-build'||ix(row.arg)!==idx)return fail('record-producer-owner');
   if(row.data.length!==sc.fields.length||new Set(row.data).size!==sc.fields.length||row.data.some(i=>!Number.isSafeInteger(i)||i<0||i>=sc.fields.length))return fail('record-permutation');
   const buildPC=pc--,fields=[];
   for(let sourceIndex=row.data.length-1;sourceIndex>=0;sourceIndex--){
    const field=row.data[sourceIndex],fieldMeta=sc.fields[field];let neg=false,tail=pc;
    if(fn.code[pc]?.op==='neg'){neg=true;pc--;}
    const literal=fn.code[pc];if(!literal)return fail('missing-literal-producer');
    let value,lexeme;
    if(fieldMeta.kind==='Int'&&literal.op==='int'){
     const n=integer(literal.arg);if(neg&&n===min)return fail('literal-neg-overflow');
     value=(neg?-n:n).toString();lexeme=neg?'-'+literal.arg:literal.arg;
    }else if(fieldMeta.kind==='Bool'&&literal.op==='bool'&&!neg&&['0','1'].includes(literal.arg)){value=literal.arg==='1';lexeme=value?'true':'false';}
    else return fail('nonliteral-or-wrong-type-producer');
    fields.unshift({source_index:sourceIndex,field,field_name:fieldMeta.name,kind:fieldMeta.kind,producer_start:pc,producer_end:tail,raw_literal:literal.arg,neg,value,lexeme});
    pc--;
   }
   reverse.unshift({slot,schema_index:idx,schema_name:sc.name,schema_sha:hash(sc),build_pc:buildPC,permutation:row.data,fields});
  }
  const start=pc+1;
  if((start===0&&cfg.pred[start].length!==0)||(start>0&&cfg.pred[start].length!==1))return fail('producer-alternate-entry');
  for(let i=start;i<=callPC;i++){
   if(!cfg.reach.has(i)||(i>start&&(cfg.pred[i].length!==1||cfg.pred[i][0]!==i-1)))return fail('producer-alternate-entry');
   const seen=new Set(),back=[...cfg.pred[i]];
   while(back.length){const prior=back.pop();if(prior===i)return fail('repeated-producer-site');if(seen.has(prior))continue;seen.add(prior);back.push(...cfg.pred[prior]);}
  }
  const callerSrc=declaration(source,fn.name),calleeSrc=declaration(source,callee.name);
  const matches=sourceLiteralCalls(source,callerSrc,callee.name).filter(x=>x.args.length===reverse.length&&x.args.every((arg,i)=>arg.length===reverse[i].fields.length&&arg.every((field,k)=>{const p=reverse[i].fields[k];return p.field_name===field.name&&p.kind===field.kind&&p.value===field.value&&p.lexeme===field.lexeme;})));
  if(matches.length!==1)return fail('source-literal-identity-ambiguous');
  const literal=matches[0];for(let i=0;i<reverse.length;i++)for(let k=0;k<reverse[i].fields.length;k++)reverse[i].fields[k].source_span=literal.args[i][k].source_span;
  const observed=uses.map(u=>({...u,value:reverse[u.slot].fields.find(f=>f.field===u.field).value}));
  const steps=[...Array.from({length:callPC-start+1},(_,i)=>instruction(fn,start+i,'caller')),...callee.code.map((_,i)=>instruction(callee,i,'callee'))];
  const cert={version:'lab151-v1',source_sha256:sha(source),raw_ir_sha256:sha(raw),schema_table_sha256:hash(p.schemas),caller_index:callerIndex,caller_name:fn.name,caller_body_ir_sha256:hash(fn.code),caller_signature_sha256:hash(exactSignature(fn)),caller_source_sha256:callerSrc.source_sha,caller_source_body_sha256:callerSrc.body_sha,caller_source_span:callerSrc.source_span,callee_index:calleeIndex,callee_name:callee.name,callee_body_ir_sha256:hash(callee.code),callee_signature_sha256:hash(exactSignature(callee)),callee_source_sha256:calleeSrc.source_sha,callee_source_body_sha256:calleeSrc.body_sha,callee_source_span:calleeSrc.source_span,call_pc:callPC,call_source_span:literal.call_span,producer_start:start,producer_end:callPC,arguments:reverse,projection_observations:observed,logical_steps:steps,logical_step_count:steps.length,logical_steps_sha256:hash(steps)};
  return {admitted:true,cert};
 }catch(e){return fail('check:'+e.message);}
}
export function verifyCertificate(raw,source,expected,cert){
 if(!cert||sha(raw)!==expected.ir_sha256||sha(source)!==expected.source_sha256)return false;
 if(!Number.isSafeInteger(expected.caller_index)||!Number.isSafeInteger(expected.call_pc)||!Number.isSafeInteger(expected.callee_index)||cert.caller_index!==expected.caller_index||cert.call_pc!==expected.call_pc||cert.callee_index!==expected.callee_index)return false;
 if(cert.raw_ir_sha256!==expected.ir_sha256||cert.source_sha256!==expected.source_sha256)return false;
 const result=derive(raw,source,cert.caller_index,cert.call_pc);
 return result.admitted&&JSON.stringify(result.cert)===JSON.stringify(cert);
}
