import fs from 'node:fs';import path from 'node:path';import {spawnSync} from 'node:child_process';
const root=path.resolve(process.argv[2]),xsh=path.resolve(process.argv[3]),cases=JSON.parse(fs.readFileSync(root+'/reference.json','utf8'));
const results=[];let failures=0;
for(const c of cases){
 const file=path.join(root,'owned-cases',c.id+'.xsh');
 if(fs.readFileSync(file,'utf8')!==c.source)throw Error('owned source mismatch '+c.id);
 const rows=[];
 for(const route of ['normal','forced']){
  const env={...process.env,XSH_PREPARED_CACHE:'off'};delete env.XSH_INTERNAL_TEST_FORCE_FRAMES;if(route==='forced')env.XSH_INTERNAL_TEST_FORCE_FRAMES='1';
  const p=spawnSync(xsh,[root+'/run_owned.xsh',file],{cwd:root,env,timeout:10000,maxBuffer:1024*1024,encoding:'utf8'});
  const r={route,status:p.status,signal:p.signal||null,error:p.error?.message||null,stdout:p.stdout||'',stderr:p.stderr||''};
  let ok=!r.signal&&!r.error;
  if(c.oracle==='success')ok&&=r.status===c.reference_status&&r.stdout===c.reference_stdout&&r.stderr==='';
  else if(c.oracle==='runtime')ok&&=r.status===c.reference_status&&r.stdout===''&&r.stderr==='vm:'+c.reference_error+'\n';
  else if(c.oracle==="budget")ok&&=r.status===3&&r.stdout===""&&r.stderr==="vm:step-limit\n";
  else if(c.oracle==='refuse')ok&&=r.status===2&&r.stdout===''&&/^refused:[^\n]+\n$/.test(r.stderr);
  else ok=false;
  r.ok=ok;if(!ok)failures++;rows.push(r);
 }
 results.push({id:c.id,oracle:c.oracle,rows});
}
fs.writeFileSync(root+'/candidate-cli.json',JSON.stringify(results,null,2)+'\n');
console.log(JSON.stringify({cases:cases.length,routes:results.length*2,failures,counts:results.reduce((o,r)=>(o[r.oracle]=(o[r.oracle]||0)+1,o),{})}));
process.exitCode=failures?1:0;
