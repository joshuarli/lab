// Supplemental preregistered complete 11x11x5 owned program matrix.
import fs from 'node:fs';import path from 'node:path';import {spawnSync} from 'node:child_process';import {createHash} from 'node:crypto';
const root=path.resolve(process.argv[2]),xsh=path.resolve(process.argv[3]);
const min=-9223372036854775808n,max=9223372036854775807n;
const values=[min,min+1n,-3037000500n,-2n,-1n,0n,1n,2n,3037000500n,max-1n,max],ops=['+','-','*','/','%'];
const spelling=a=>a===min?'(0 - 9223372036854775807 - 1)':a.toString();
const classify=(a,b,op)=>{
 if(['/','%'].includes(op)&&b===0n)return {status:3,stdout:'',error:'division-by-zero'};
 if(['/','%'].includes(op)&&a===min&&b===-1n)return {status:3,stdout:'',error:'integer-overflow'};
 let n=op==='+'?a+b:op==='-'?a-b:op==='*'?a*b:op==='/'?a/b:a%b;
 return n<min||n>max?{status:3,stdout:'',error:'integer-overflow'}:{status:0,stdout:n.toString()+'\n',error:'success'};
};
const owned=[];
for(const op of ops)for(const a of values)for(const b of values){
 const id='b'+String(owned.length).padStart(3,'0'),source='pure op(a: Int, b: Int) -> Int { a '+op+' b }\npure main() -> Int { op('+spelling(a)+', '+spelling(b)+') }\nprint main()\n';
 owned.push({id,a:a.toString(),b:b.toString(),op,source,sha256:createHash('sha256').update(source).digest('hex'),math:classify(a,b,op)});
}
fs.writeFileSync(root+'/boundary-fixtures.json',JSON.stringify(owned)+'\n');
const dir=root+'/boundary-cases';fs.mkdirSync(dir,{recursive:true});
const raw=[],runner=[];let holds=0,diff=0,rawDiff=0;
for(const c of owned){
 const file=c.id+'.xsh';fs.writeFileSync(path.join(dir,file),c.source);
 const routes=[];
 for(const route of ['normal','forced']){
  const env={...process.env,XSH_PREPARED_CACHE:'off'};delete env.XSH_INTERNAL_TEST_FORCE_FRAMES;if(route==='forced')env.XSH_INTERNAL_TEST_FORCE_FRAMES='1';
  const p=spawnSync(xsh,[file],{cwd:dir,env,encoding:'utf8',timeout:10000,maxBuffer:1024*1024});
  const r={route,status:p.status,signal:p.signal||null,error:p.error?.message||null,stdout:p.stdout||'',stderr:p.stderr||''};
  r.class=r.status===0?'success':r.status===3&&/err: integer-overflow: integer overflow/.test(r.stderr)?'integer-overflow':r.status===3&&/err: division-by-zero: division by zero/.test(r.stderr)?'division-by-zero':'other';
  r.matched=!r.error&&!r.signal&&r.status===c.math.status&&r.stdout===c.math.stdout&&r.class===c.math.error&&(r.status!==0||r.stderr==='');
  if(!r.matched)diff++;
  routes.push(r);
 }
 if(routes[0].stderr!==routes[1].stderr)rawDiff++;
 const ok=routes.every(r=>r.matched),a=routes[0];if(!ok)holds++;
 raw.push({...c,routes});
 runner.push({id:c.id,source:c.source,oracle:ok?(a.status===0?'success':'runtime'):'hold',reference_status:a.status,reference_stdout:a.stdout,reference_error:a.class});
}
fs.writeFileSync(root+'/boundary-raw.jsonl',raw.map(x=>JSON.stringify(x)).join('\n')+'\n');
fs.writeFileSync(root+'/boundary-runner.json',JSON.stringify(runner)+'\n');
console.log(JSON.stringify({cases:owned.length,referenceRuns:owned.length*2,mathDifferences:diff,holds,rawRouteDifferences:rawDiff,results:runner.reduce((o,r)=>(o[r.oracle]=(o[r.oracle]||0)+1,o),{})}));
