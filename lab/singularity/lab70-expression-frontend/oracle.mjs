// Independent actual Rust AST structural query oracle.
// Enumerate every bounded operator tree without any precedence table.
import fs from 'node:fs';import path from 'node:path';import {spawnSync} from 'node:child_process';
const root=path.resolve(process.argv[2]),xsht=path.resolve(process.argv[3]),selection=JSON.parse(fs.readFileSync(root+'/selection.json','utf8'));
const casesDir=root+'/cases';fs.mkdirSync(casesDir,{recursive:true});
const prefix='let _lab70 = ',prefixBytes=Buffer.byteLength(prefix);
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
function run(args){
 const p=spawnSync(xsht,args,{cwd:casesDir,encoding:'utf8',timeout:15000,maxBuffer:2*1024*1024});
 const r={args,status:p.status,signal:p.signal||null,error:p.error?.message||null,stdout:p.stdout||'',stderr:p.stderr||''};receipt.push(r);
 return r;
}
function ast(r){
 if(r.error||r.signal||r.stderr)return null;
 try{return JSON.parse(r.stdout);}catch{return null;}
}
const out=[];
for(const c of selection.cases) {
 const file=String(c.id).padStart(3,'0')+'.xsh';
 fs.writeFileSync(casesDir+'/'+file,prefix+c.source+'\n');
 const parsed=run(['ast','--format','json',file]),parsedJson=ast(parsed);
 const result={...c,oracle:'hold',why:'',tree:[],parser_status:parsed.status,parser_diagnostics:parsedJson?.diagnostics||[],alternatives:0,query_matches:[],groups: c.groups};
 if(!parsedJson||![0,2].includes(parsed.status)){result.why='parser-transport';out.push(result);continue;}
 if(c.scope_unsupported){result.oracle='refuse';result.why='scope';out.push(result);continue;}
 if(parsed.status===2){result.oracle='refuse';result.why='rust-parser-diagnostic';out.push(result);continue;}
 let trees;try{trees=alternatives(c.tokens);}catch(e){result.why=e.message;out.push(result);continue;}
 result.alternatives=trees.length;
 if(!trees.length){result.why='no-bounded-alternative';out.push(result);continue;}
 const patterns=new Map();for(const t of trees){const p=pattern(t),prev=patterns.get(p)||[];prev.push(t);patterns.set(p,prev);}
 let unknown=false,matches=[];
 for(const [p,ts] of patterns){
   const r=run(['grep',p,file]);
   const summary=r.stdout.trimEnd().split('\n').at(-1),m=/^(\d+) match(?:es)?$/.exec(summary||'');
   if(r.error||r.signal||r.stderr||![0,1].includes(r.status)||!m){unknown=true;result.query_matches.push({pattern:p,status:r.status,count:null});continue;}
   const count=Number(m[1]);result.query_matches.push({pattern:p,status:r.status,count});
   if(count===1&&r.status===0)matches.push(...ts);else if(count>0||r.status===0)unknown=true;
 }
 if(unknown){result.why='query-unavailable-or-nonunique';out.push(result);continue;}
 if(matches.length!==1){result.why=matches.length?'ambiguous-shape':'no-structural-match';out.push(result);continue;}
 const tree=preorder(matches[0]),groups=tree.filter(n=>n.group_start>=0);
 let groupsOK=true;
 for(const g of groups){
   const q=run(['ast','--at',String(prefixBytes+g.group_start),'--format','json',file]),json=ast(q);
   const findings=json?.findings?.filter(f=>f.kind==='paren'&&f.start===prefixBytes+g.group_start)||[];
   if(q.status!==0||findings.length!==1||findings[0].end!==prefixBytes+g.group_end)groupsOK=false;
 }
 if(!groupsOK){result.why='cst-group-range-unavailable';out.push(result);continue;}
 result.oracle='accept';result.why='unique-actual-structural-query';result.tree=tree;
 out.push(result);
}
fs.writeFileSync(root+'/raw-oracle.jsonl',receipt.map(r=>JSON.stringify(r)).join('\n')+'\n');
fs.writeFileSync(root+'/oracle-cases.json',JSON.stringify(out,null,2)+'\n');
let groups={};for(const c of out){const k=c.oracle+':'+c.why;groups[k]=(groups[k]||0)+1;}
console.log(JSON.stringify({cases:out.length,groups,queries:receipt.length,alternatives:out.reduce((n,c)=>n+c.alternatives,0),qualifiedNodes:out.filter(c=>c.oracle==='accept').reduce((n,c)=>n+c.tree.length,0),qualifiedGroups:out.filter(c=>c.oracle==='accept').reduce((n,c)=>n+c.tree.filter(t=>t.group_start>=0).length,0)},null,2));
