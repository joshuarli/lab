// Independent actual Rust AST structural query oracle.
// Enumerate every bounded operator tree without any precedence table.
import fs from 'node:fs';import path from 'node:path';import {spawnSync} from 'node:child_process';
const root=path.resolve(process.argv[2]),xsht=path.resolve(process.argv[3]),selection=JSON.parse(fs.readFileSync(root+'/selection.json','utf8'));
const casesDir=root+'/cases';fs.mkdirSync(casesDir,{recursive:true});
const binary=new Set(['??','or','and','==','!=','<','<=','>','>=','+','-','*','/','%']);
const atom=t=>(t.tag===0&&/^[a-z_][a-z0-9_]*$/.test(t.text))||(t.tag===3&&/^[0-9]+$/.test(t.text))||(t.tag===2&&['true','false','null'].includes(t.text));
function alternatives(ts){
 const memo=new Map(),limit=128;
 function solve(i,j){
   const key=i+':'+j;if(memo.has(key))return memo.get(key);let results=[];
   const add=(kind,text,children,groupStart=-1,groupEnd=-1)=>{
     if(results.length>=limit)throw Error('alternative-limit');
     results.push({kind,text,start:ts[i].start,end:ts[j-1].end,group_start:groupStart,group_end:groupEnd,children});
   };
   if(i>=j){memo.set(key,[]);return [];}
   if(j===i+1&&atom(ts[i]))add('atom',ts[i].text,[]);
   function closeAt(open){
     let d=0;for(let k=open;k<j;k++){if(ts[k].text==='(')d++;if(ts[k].text===')'&&--d===0)return k;}
     return -1;
   }
   if(ts[i].text==='('&&closeAt(i)===j-1){
     for(const child of solve(i+1,j-1))add('group','()',[child],ts[i].start,ts[j-1].end);
   }
   if(['!','-'].includes(ts[i].text))for(const child of solve(i+1,j))add('unary',ts[i].text,[child]);
   let dep=0;
   for(let k=i;k<j;k++){
     const t=ts[k].text;
     if(t==='(')dep++;
     else if(t===')')dep--;
     else if(dep===0&&k>i&&k<j-1&&binary.has(t))for(const left of solve(i,k))for(const right of solve(k+1,j))add('binary',t,[left,right]);
   }
   if(j>=i+3&&atom(ts[i])&&ts[i].tag===0&&ts[i+1].text==='('&&ts[i].end===ts[i+1].start&&closeAt(i+1)===j-1){
     const base=solve(i,i+1)[0];let parts=[],part=i+2,d=0,valid=true;
     for(let k=i+2;k<j-1;k++){
       if(ts[k].text==='(')d++;
       else if(ts[k].text===')')d--;
       else if(ts[k].text===','&&d===0){
         if(part===k){valid=false;break;}
         parts.push(solve(part,k));part=k+1;
       }
     }
     if(part<j-1)parts.push(solve(part,j-1));
     if(valid&&parts.every(x=>x.length)) {
       const extend=(idx,children)=>{
         if(idx===parts.length){add('call','call',[base,...children],ts[i+1].start,ts[j-1].end);return;}
         for(const p of parts[idx])extend(idx+1,[...children,p]);
       };
       extend(0,[]);
     }
   }
   const uniq=[...new Map(results.map(t=>[JSON.stringify(t),t])).values()];
   memo.set(key,uniq);return uniq;
 }
 return solve(0,ts.length);
}
function pattern(t){
 if(t.kind==='atom')return t.text;
 if(t.kind==='group')return '('+pattern(t.children[0])+')';
 if(t.kind==='unary')return t.text+'('+pattern(t.children[0])+')';
 if(t.kind==='binary')return '('+pattern(t.children[0])+') '+t.text+' ('+pattern(t.children[1])+')';
 if(t.kind==='call')return pattern(t.children[0])+'('+t.children.slice(1).map(c=>'('+pattern(c)+')').join(', ')+')';
 throw Error('unsupported pattern kind');
}
function preorder(t){
 const {children,...node}=t;return [{...node,arity:children.length},...children.flatMap(preorder)];
}
const receipt=[];
function run(args,id){
 const p=spawnSync(xsht,args,{cwd:casesDir,encoding:'utf8',timeout:15000,maxBuffer:2*1024*1024});
 const r={id,args,status:p.status,signal:p.signal||null,error:p.error?.message||null,stdout:p.stdout||'',stderr:p.stderr||''};receipt.push(r);return r;
}
function ast(r){if(r.error||r.signal||r.stderr)return null;try{return JSON.parse(r.stdout);}catch{return null;}}
function atLine(source,start){return Buffer.from(source).subarray(0,start).filter(b=>b===10).length+1;}
function checkGrep(r,file,line){
 if(r.error||r.signal||r.stderr||![0,1].includes(r.status))return null;
 const rows=r.stdout.trimEnd().split('\n'),m=/^(\d+) match(?:es)?$/.exec(rows.pop()||'');
 if(!m||Number(m[1])!==rows.length||(rows.length>0)!==(r.status===0))return null;
 const lineRows=rows.map(row=>{const p=new RegExp('^'+file.replaceAll('.','\\.')+':(\\d+):').exec(row);return p?Number(p[1]):null;});
 if(lineRows.some(x=>x===null))return null;
 return lineRows.filter(x=>x===line).length;
}
const out=[];
for(const c of selection.cases){
 const file=String(c.id).padStart(3,'0')+'.xsh';fs.writeFileSync(casesDir+'/'+file,c.source);
 const query=run(['ast','--format','json',file],c.id),json=ast(query);
 const result={...c,oracle:'hold',why:'',parser_status:query.status,parser_diagnostics:json?.diagnostics||[],declarations:json?.findings||[],group_checks:[],statements:[]};
 if(!json||![0,2].includes(query.status)){result.why='parser-transport';out.push(result);continue;}
 if(c.derived){
  if(query.status===2&&json.diagnostics.length){result.oracle='refuse';result.why='rust-parser-diagnostic';}else result.why='derived-malformed-not-rejected-by-rust';
  out.push(result);continue;
 }
 if(!c.framing){result.oracle='refuse';result.why='scope';out.push(result);continue;}
 if(query.status===2){result.oracle='refuse';result.why='rust-parser-diagnostic';out.push(result);continue;}
 const [decl]=json.findings;
 if(json.findings.length!==1||decl.kind!==c.header.kind||decl.name!==c.header.name||decl.start!==0||decl.end!==Buffer.byteLength(c.source)){result.why='declaration-range-unavailable';out.push(result);continue;}
 const gs=[],stack=[];
 for(const t of c.tokens){if(['(','{'].includes(t.text))stack.push(t);else if([')','}'].includes(t.text)){const open=stack.pop();if(!open||[open.text,t.text].join('')!== (t.text===')'?'()':'{}'))throw Error('selector group imbalance');gs.push({kind:t.text===')'?'paren':'brace',start:open.start,end:t.end});}}
 if(stack.length)throw Error('selector unclosed group');
 let groupsOK=true;
 for(const g of gs){
  const q=run(['ast','--at',String(g.start),'--format','json',file],c.id),j=ast(q),found=j?.findings?.filter(f=>f.kind===g.kind&&f.start===g.start)||[];
  const ok=q.status===0&&found.length===1&&found[0].end===g.end;groupsOK&&=ok;result.group_checks.push({...g,ok});
 }
 if(!groupsOK){result.why='cst-group-range-unavailable';out.push(result);continue;}
 let all=true;
 for(const stmt of c.framing.statements){
  const row={kind:stmt.kind,target:stmt.target,op:stmt.op,start:stmt.start,end:stmt.end,tree:[],alternatives:0,queries:[],why:''};result.statements.push(row);
  if(!stmt.expr.length){row.why='no-expression-source-form';continue;}
  const line=atLine(c.source,stmt.expr[0].start);let trees;try{trees=alternatives(stmt.expr);}catch(e){row.why=e.message;all=false;continue;}
  row.alternatives=trees.length;
  if(!trees.length){row.why='no-bounded-alternative';all=false;continue;}
  const patterns=new Map();
  // Transparent outer parentheses avoid '-' option transport for every query.
  for(const t of trees){const p='('+pattern(t)+')',prev=patterns.get(p)||[];prev.push(t);patterns.set(p,prev);}
  let unknown=false,matches=[];
  for(const [p,ts] of patterns){
   const r=run(['grep',p,file],c.id),count=checkGrep(r,file,line);row.queries.push({pattern:p,line,status:r.status,count});
   if(count===null||count>1){unknown=true;continue;}
   if(count===1)matches.push(...ts);
  }
  if(unknown||matches.length!==1){row.why=unknown?'query-unavailable-or-nonunique':matches.length?'ambiguous-shape':'no-structural-match';all=false;continue;}
  row.tree=preorder(matches[0]);row.why='unique-actual-structural-query';
 }
 if(all){result.oracle='accept';result.why='complete-declaration-cst-and-expressions';}else result.why='one-or-more-statement-expression-holds';
 out.push(result);
}
fs.writeFileSync(root+'/raw-oracle.jsonl',receipt.map(r=>JSON.stringify(r)).join('\n')+'\n');
fs.writeFileSync(root+'/oracle-cases.json',JSON.stringify(out,null,2)+'\n');
const statuses={};for(const c of out){const k=c.oracle+':'+c.why;statuses[k]=(statuses[k]||0)+1;}
console.log(JSON.stringify({count:out.length,statuses,queries:receipt.length,qualified:out.filter(c=>c.oracle==='accept').map(c=>({id:c.id,name:c.header.name,statements:c.statements.map(s=>s.kind),groups:c.groups})),holds:out.filter(c=>c.oracle==='hold').map(c=>({id:c.id,name:c.header?.name,why:c.why,statement:c.statements.map(s=>s.why)})),nodes:out.filter(c=>c.oracle==='accept').flatMap(c=>c.statements.flatMap(s=>s.tree)).length},null,2));
