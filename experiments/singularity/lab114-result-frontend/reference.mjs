import fs from 'node:fs';import path from 'node:path';import {spawnSync} from 'node:child_process';
const root=path.resolve(process.argv[2]),xsh=path.resolve(process.argv[3]),fixtures=JSON.parse(fs.readFileSync(root+'/fixtures.json','utf8'));
const dir=root+'/owned-cases';fs.mkdirSync(dir,{recursive:true});
const output=[];
const kind=r=>r.status===0?'success':r.status===3&&/err: integer-overflow: integer overflow/.test(r.stderr)?'integer-overflow':r.status===3&&/err: division-by-zero: division by zero/.test(r.stderr)?'division-by-zero':r.status===3&&/err: index-out-of-range:/.test(r.stderr)?'index-out-of-range':'other-error';
const canonical=x=>Array.isArray(x)?x.map(canonical):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x;
function matched(c,r){if(c.aggregate){try{return JSON.stringify(canonical(JSON.parse(r.stdout)))===JSON.stringify(canonical(c.expected));}catch{return false;}}return r.stdout===c.expected;}
for(const c of fixtures){
 const file=c.id+'.xsh';fs.writeFileSync(path.join(dir,file),c.source);
 const routes=[];
 for(const route of ['normal','forced']){
  const env={...process.env,XSH_PREPARED_CACHE:'off'};delete env.XSH_INTERNAL_TEST_FORCE_FRAMES;if(route==='forced')env.XSH_INTERNAL_TEST_FORCE_FRAMES='1';
  const p=spawnSync(xsh,[file],{cwd:dir,env,timeout:10000,maxBuffer:1024*1024,encoding:'utf8'});
  const r={route,status:p.status,signal:p.signal||null,error:p.error?.message||null,stdout:p.stdout||'',stderr:p.stderr||''};r.class=kind(r);routes.push(r);
 }
 const [a,b]=routes;let oracle='hold',why='';
 if(a.signal||b.signal||a.error||b.error||a.status!==b.status||a.stdout!==b.stdout||a.class!==b.class){why='reference-route-difference';}
 else if(c.kind==='success'&&a.status===0&&a.stderr===''&&matched(c,a)){oracle='success';}
 else if(c.kind==='runtime'&&a.status===3&&a.stdout===''&&['integer-overflow','division-by-zero','index-out-of-range'].includes(a.class)&&(c.expected===null||a.class===c.expected)){oracle='runtime';}
 else if(c.kind==='static-refuse'&&a.status!==0&&a.status!==3&&a.stdout===''){oracle='refuse';why='actual-reference-rejected';}
 else if(c.kind==='scope-refuse'){oracle='refuse';why='explicit-scope';}
 else why='reference-disagrees-with-predeclared-class';
 output.push({...c,oracle,why,reference_status:a.status,reference_stdout:a.stdout,reference_error:a.class,routes,raw_equal:a.stderr===b.stderr});
}
fs.writeFileSync(root+'/reference.json',JSON.stringify(output,null,2)+'\n');
console.log(JSON.stringify(output.map(c=>({id:c.id,kind:c.kind,oracle:c.oracle,why:c.why,status:c.reference_status,stdout:c.reference_stdout,error:c.reference_error,raw_equal:c.raw_equal})),null,2));
