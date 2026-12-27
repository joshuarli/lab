// Independent official lexical projection, not a Rust AST reconstruction.
import {createHash} from 'node:crypto';
const allowedName=n=>/^(?:core\/tests\/|tests\/).+\.xsh(?:~\d+)?$/.test(n)&&!/held|sealed|codemode|bench/i.test(n);
const ops=new Set(['??','or','and','==','!=','<','<=','>','>=','+','-','*','/','%']), cmp=new Set(['==','!=','<','<=','>','>=']);
const ident=t=>t?.tag===0&&/^[a-z_][a-z0-9_]*$/.test(t.text);
const type=t=>t?.tag===0&&/^[A-Z][A-Za-z0-9_]*$/.test(t.text);
const atom=t=>ident(t)||(t?.tag===3&&/^[0-9]+$/.test(t.text))||(t?.tag===2&&['true','false','null'].includes(t.text));
const syntax=t=>atom(t)||ops.has(t.text)||['!','(',')',','].includes(t.text);
function exprScope(ts){
 if(!ts.length||!(atom(ts[0])||["!","-","("].includes(ts[0].text))||!(atom(ts.at(-1))||ts.at(-1).text===")")||ts.length>22||ts.some(t=>!syntax(t))||ts.filter(t=>ops.has(t.text)).length>5||ts.filter(t=>cmp.has(t.text)).length>1||ts.filter(t=>t.text==='(').length>5)return false;
 let levels=[new Set()];
 for(let i=0;i<ts.length;i++){
  const t=ts[i],prev=ts[i-1];
  if(t.text==='('){if(prev&&(atom(prev)||prev.text===')')&&!(ident(prev)&&prev.end===t.start))return false;levels.push(new Set());}
  if(t.text===')'&&levels.length>1)levels.pop();
  if(['and','or'].includes(t.text)){levels.at(-1).add(t.text);if(levels.at(-1).size>1)return false;}
 }
 return true;
}
function header(ts){
 if(!['pure','proc'].includes(ts[0]?.text)||!ident(ts[1])||ts[2]?.text!=='(')return null;
 let at=3,params=[];
 while(ts[at]?.text!==')'){
  if(!ident(ts[at])||ts[at+1]?.text!==':'||!type(ts[at+2]))return null;
  params.push({name:ts[at].text,type_name:ts[at+2].text,start:ts[at].start,end:ts[at+2].end});at+=3;
  if(ts[at]?.text===','){at++;continue;}break;
 }
 if(ts[at]?.text!==')')return null;
 const param_start=ts[2].start,param_end=ts[at++].end;let return_type='';
 if(ts[at]?.text==='->'){if(!type(ts[at+1]))return null;return_type=ts[at+1].text;at+=2;}
 if(ts[at]?.text!=='{')return null;
 return {at,kind:ts[0].text,name:ts[1].text,params,param_start,param_end,return_type};
}
function statement(ts){
 if(!ts.length)return null;
 let kind='expr',target='',op='',expr=ts;
 if(['let','var'].includes(ts[0].text)){
   if(!ident(ts[1])||ts[2]?.text!=='=')return null;
   kind=ts[0].text;target=ts[1].text;op='=';expr=ts.slice(3);
 }else if(ts[0].text==='return'){kind='return';expr=ts.slice(1);}
 else if(ident(ts[0])&&ts[1]?.text==='='){kind='assign';target=ts[0].text;op='=';expr=ts.slice(2);}
 else if(ident(ts[0])&&['+','-','*','/','%'].includes(ts[1]?.text)&&ts[2]?.text==='='&&ts[1].end===ts[2].start){kind='assign';target=ts[0].text;op=ts[1].text+'=';expr=ts.slice(3);}
 if(!expr.length&&kind!=='return')return null;
 if(expr.length&&!exprScope(expr))return null;
 return {kind,target,op,start:ts[0].start,end:ts.at(-1).end,expr};
}
function framing(ts,h){
 let rows=[],part=[],depth=0,semi=false,comment=false;
 const flush=()=>{if(!part.length)return true;const s=statement(part);part=[];if(!s)return false;rows.push(s);return true;};
 for(const t of ts.slice(h.at+1,-1)){
  if(['{','}'].includes(t.text))return null;
  if(t.tag===14){comment=true;continue;}
  if(t.tag===15||t.tag===24){if(depth||!flush())return null;if(t.tag===24)semi=true;continue;}
  if(t.text==='(')depth++;
  else if(t.text===')')depth--;
  if(depth<0)return null;
  part.push(t);
 }
 if(depth||!flush()||rows.length>8)return null;
 return {statements:rows,semi,comment};
}
const groups=new Map(['single-tail','binding','assignment','compound-assignment','return','multi-statement','explicit-separator','multi-parameter','unsupported'].map(g=>[g,new Set()]));
const selected=new Map();let ordinal=-1,eligible=0,observed=0;
async function* lines(input){let pieces=[];for await(const chunk of input){let start=0;while(start<chunk.length){const stop=chunk.indexOf(10,start);if(stop<0){pieces.push(chunk.subarray(start));break;}pieces.push(chunk.subarray(start,stop));yield Buffer.concat(pieces).toString('utf8');pieces=[];start=stop+1;}}if(pieces.length)throw Error('missing final LF');}
const white=b=>b.every(n=>[9,10,13,32].includes(n));
const sha=b=>createHash('sha256').update(b).digest('hex');
for await(const line of lines(process.stdin)){
 const r=JSON.parse(line);ordinal++;if(r.refused||!allowedName(r.name))continue;
 const b=Buffer.from(r.source,'utf8');if(b.length>262144||b.toString('utf8')!==r.source)continue;eligible++;
 const tokens=r.tokens.map(t=>({tag:t[0],keyword:t[1],start:t[2],end:t[3],text:b.subarray(t[2],t[3]).toString('utf8')}));
 for(let i=0;i<tokens.length;i++){
  const tok=tokens[i];if(tokens[i-1]?.text==="export")continue;if(tok.tag!==2||!['pure','proc'].includes(tok.text))continue;
  const h=header(tokens.slice(i,i+30));if(!h)continue;let end=-1,depth=0;
  for(let j=i+h.at;j<Math.min(tokens.length,i+100);j++){if(tokens[j].text==='{')depth++;if(tokens[j].text==='}'&&--depth===0){end=j;break;}}
  if(end<0)continue;
  const start=tok.start,stop=tokens[end].end;if(stop-start>1024||r.diagnostics.some(d=>d[1]<stop&&d[2]>start))continue;
  const source=b.subarray(start,stop).toString('utf8');
  const ts=tokens.slice(i,end+1).map(t=>({...t,start:t.start-start,end:t.end-start}));
  let prev=0,gaps=true;for(const t of ts){if(t.start<prev||!white(b.subarray(start+prev,start+t.start)))gaps=false;prev=t.end;}if(!gaps||prev!==stop-start)continue;
  const localHeader=header(ts),f=framing(ts,localHeader);observed++;
  let gs=[];
  if(!f)gs=['unsupported'];else{
   if(f.statements.length===1&&f.statements[0].kind==='expr')gs.push('single-tail');
   if(f.statements.some(s=>['let','var'].includes(s.kind)))gs.push('binding');
   if(f.statements.some(s=>s.kind==='assign'))gs.push('assignment');
   if(f.statements.some(s=>s.kind==='assign'&&s.op!=='='))gs.push('compound-assignment');
   if(f.statements.some(s=>s.kind==='return'))gs.push('return');
   if(f.statements.length>=2)gs.push('multi-statement');
   if(f.semi)gs.push('explicit-separator');
   if(localHeader.params.length>=2)gs.push('multi-parameter');
  }
  gs=gs.filter(g=>groups.get(g).size<8&&!groups.get(g).has(source));if(!gs.length)continue;
  for(const g of gs)groups.get(g).add(source);
  const seen=selected.get(source);if(seen){seen.groups.push(...gs);continue;}
  selected.set(source,{ordinal,name:r.name,origin_start:start,source_sha256:sha(source),source,groups:gs,tokens:ts,header:localHeader,framing:f,derived:false});
 }
}
const cases=[...selected.values()].map((r,id)=>({id,...r}));
// Independently frozen malformed transformations on first scoped actual witnesses.
const derivations=[];
const donor=[...cases].find(c=>c.framing?.statements.some(s=>['let','var'].includes(s.kind)&&s.expr.length));
const returnDonor=[...cases].find(c=>c.framing?.statements.some(s=>s.kind==='return'&&s.expr.length));
function derived(c,mutation,start,end,replacement){if(!c)return;const b=Buffer.from(c.source),source=Buffer.concat([b.subarray(0,start),Buffer.from(replacement),b.subarray(end)]).toString('utf8');derivations.push({id:cases.length+derivations.length,ordinal:c.ordinal,name:c.name,origin_start:c.origin_start,source_sha256:sha(source),source,groups:['malformed'],tokens:[],header:null,framing:null,derived:true,donor_id:c.id,mutation,start,end,replacement});}
if(donor){const s=donor.framing.statements.find(s=>['let','var'].includes(s.kind)&&s.expr.length);derived(donor,'remove binding initializer',s.expr[0].start,s.expr.at(-1).end,'');}
if(returnDonor){const s=returnDonor.framing.statements.find(s=>s.kind==='return'&&s.expr.length);derived(returnDonor,'append missing operand',s.expr.at(-1).end,s.expr.at(-1).end,' +');}
const first=cases.find(c=>c.framing);if(first)derived(first,'remove final brace',Buffer.byteLength(first.source)-1,Buffer.byteLength(first.source),'');
console.log(JSON.stringify({all_full_rows:ordinal+1,eligible_rows:eligible,observed_functions:observed,group_counts:[...groups].map(([name,set])=>({name,count:set.size})),cases:[...cases,...derivations]},null,2));
