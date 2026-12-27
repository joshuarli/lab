// Byte-framed read-only projection of official exposed lexer rows.
// No AST reconstruction or source execution here.
import { once } from 'node:events';
const allowedName=n=>/^(?:core\/tests\/|tests\/).+\.xsh(?:~\d+)?$/.test(n)&&!/held|sealed|codemode|bench/i.test(n);
const ops=new Set(['??','or','and','==','!=','<','<=','>','>=','+','-','*','/','%']);
const comparison=new Set(['==','!=','<','<=','>','>=']);
const additive=new Set(['+','-']),multiplicative=new Set(['*','/','%']);
const atom=t=>(t.tag===0&&/^[a-z_][a-z0-9_]*$/.test(t.text))||(t.tag===3&&/^[0-9]+$/.test(t.text))||(t.tag===2&&['true','false','null'].includes(t.text));
const allowed=t=>atom(t)||ops.has(t.text)||['!','(',')',','].includes(t.text);
const groupsWanted=new Set(['mixed-arithmetic','left-chain','right-fallback','fallback-mix','unary','groups','call','multi-args','comparison','logical','simple-binary','malformed','scope-unsupported']);
const groupSets=new Map([...groupsWanted].map(g=>[g,new Set()]));
const selected=new Map();let ordinal=-1,eligibleRows=0,fragments=0;
async function* lines(input) {
 let pieces=[];for await(const chunk of input){let start=0;while(start<chunk.length){const stop=chunk.indexOf(10,start);if(stop<0){pieces.push(chunk.subarray(start));break;}pieces.push(chunk.subarray(start,stop));yield Buffer.concat(pieces).toString('utf8');pieces=[];start=stop+1;}}if(pieces.length)throw Error('corpus missing final LF');
}
const horizontal=b=>b.every(n=>n===32||n===9);
function selectGroups(ts) {
 const spell=ts.map(t=>t.text),binary=spell.filter(x=>ops.has(x)),comparisons=binary.filter(x=>comparison.has(x)).length;
 const opens=spell.filter(x=>x==='(').length;
 if(binary.length>5||opens>5)return [];
 let unsupported=ts.some(t=>!allowed(t));
 const scopeTags=new Set([25,20,21,48]);
 if(unsupported) return ts.some(t=>scopeTags.has(t.tag))?['scope-unsupported']:[];
 if(comparisons>1)return ['scope-unsupported'];
 let balance=0,badBalance=false,logicalSets=[new Set()],mixed=false,call=false,group=false,unary=false,adjacent=false,computed=false;
 for(let i=0;i<ts.length;i++){
   const t=ts[i],prev=ts[i-1],p=prev?.text;
   if(t.text==='('){
     if(prev&&(atom(prev)||p===')')) {
       if(prev.tag===0&&prev.end===t.start)call=true;
       else computed=true;
     } else group=true;
     balance++;logicalSets.push(new Set());
   } else if(t.text===')'){
     balance--;if(balance<0)badBalance=true;
     if(logicalSets.length>1)logicalSets.pop();
   } else if(t.text==='and'||t.text==='or'){
     logicalSets.at(-1).add(t.text);if(logicalSets.at(-1).size>1)mixed=true;
   }
   if((t.text==='-'||t.text==='!')&&(!prev||ops.has(p)||p==='('||p===','||p==='!'))unary=true;
   if(prev&&atom(prev)&&atom(t))adjacent=true;
 }
 if(mixed||computed)return ['scope-unsupported'];
 let out=[];
 if(binary.some(x=>additive.has(x))&&binary.some(x=>multiplicative.has(x)))out.push('mixed-arithmetic');
 if(binary.filter(x=>additive.has(x)).length>=2||binary.filter(x=>multiplicative.has(x)).length>=2)out.push('left-chain');
 if(binary.filter(x=>x==='??').length>=2)out.push('right-fallback');
 if(binary.includes('??')&&binary.some(x=>x!=='??'))out.push('fallback-mix');
 if(unary)out.push('unary');
 if(group)out.push('groups');
 if(call)out.push('call');
 if(call&&spell.includes(','))out.push('multi-args');
 if(comparisons)out.push('comparison');
 if(binary.some(x=>x==='and'||x==='or'))out.push('logical');
 if(binary.length===1)out.push('simple-binary');
 const last=spell.at(-1);
 if(!ts.length||balance!==0||badBalance||adjacent||ops.has(last)||['!',',','('].includes(last))out.push('malformed');
 return out;
}
for await(const line of lines(process.stdin)){
 const r=JSON.parse(line);ordinal++;
 if(r.refused||!allowedName(r.name))continue;
 const b=Buffer.from(r.source,'utf8');if(b.length>262144||b.toString('utf8')!==r.source)continue;eligibleRows++;
 for(let i=0;i+2<r.tokens.length;i++) {
   const [t,name,eq]=r.tokens.slice(i,i+3);
   if(t[0]!==2||!['let','var','const'].includes(b.subarray(t[2],t[3]).toString('utf8'))||name[0]!==0||eq[0]!==34)continue;
   if(!/^[a-z_][a-z0-9_]*$/.test(b.subarray(name[2],name[3]).toString('utf8')))continue;
   const lineStart=t[2]===0 ? 0 : Math.max(b.lastIndexOf(10,t[2]-1),b.lastIndexOf(13,t[2]-1))+1;
   if(!horizontal(b.subarray(lineStart,t[2])))continue;
   let start=eq[3],end=start;
   while(end<b.length&&b[end]!==10&&b[end]!==13)end++;
   const after=[];for(let j=i+3;j<r.tokens.length;j++){
      const u=r.tokens[j];if(u[2]>=end||u[0]===53||u[0]===15)break;
      if(u[0]===14){end=u[2];break;}
      after.push(u);
   }
   while(start<end&&(b[start]===32||b[start]===9))start++;
   while(end>start&&(b[end-1]===32||b[end-1]===9))end--;
   if(end-start>160||after.length>22||after.some(u=>u[2]<start||u[3]>end)||r.diagnostics.some(d=>d[1]<end&&d[2]>start))continue;
   if(r.continuations.some(c=>Number.isInteger(c)&&c>=start&&c<=end))continue;
   const ts=after.map(u=>({tag:u[0],keyword:u[1],start:u[2]-start,end:u[3]-start,text:b.subarray(u[2],u[3]).toString('utf8')}));
   if(!ts.every((u,j)=>u.start>=0&&u.end<=end-start&&(j===0||ts[j-1].end<=u.start)))continue;
   // Ensure actual lexer accounted for every non-horizontal source byte.
   let prior=0,gaps=true;for(const u of ts){if(!horizontal(b.subarray(start+prior,start+u.start)))gaps=false;prior=u.end;}
   if(!gaps||!horizontal(b.subarray(start+prior,end)))continue;
   const source=b.subarray(start,end).toString('utf8');fragments++;
   const gs=selectGroups(ts).filter(g=>groupSets.has(g)&&!groupSets.get(g).has(source)&&groupSets.get(g).size<8);
   if(!gs.length)continue;
   for(const g of gs)groupSets.get(g).add(source);
   const prev=selected.get(source);
   if(prev){for(const g of gs)if(!prev.groups.includes(g))prev.groups.push(g);continue;}
   selected.set(source,{ordinal,name:r.name,origin_start:start,source,groups:gs,tokens:ts,scope_unsupported:gs.includes('scope-unsupported')});
 }
}
const result={all_full_rows:ordinal+1,eligible_source_rows:eligibleRows,scanned_fragments:fragments,groups:[...groupSets].map(([group,values])=>({group,count:values.size})),cases:[...selected.values()].map((r,index)=>({id:index,...r}))};
process.stdout.write(JSON.stringify(result,null,2)+'\n');
