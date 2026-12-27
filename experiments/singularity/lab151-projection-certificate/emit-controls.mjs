import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import {spawnSync} from 'node:child_process';
const compiler=path.resolve(process.argv[2]),xsh=path.resolve(process.argv[3]);
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const manifest=fs.readFileSync(compiler+'/manifest.txt','utf8').trim().split('\n');
for(const name of ['pipeline.xsh','schemas.xsh','parser.xsh','control_parser.xsh','function_parser.xsh','lexer.xsh','numeric.xsh','run_owned.xsh']){const pin=manifest.find(x=>x.endsWith('  '+name));if(!pin||pin.split('  ')[0]!==sha(fs.readFileSync(compiler+'/'+name)))throw Error('source pin '+name);}
if(sha(fs.readFileSync(xsh))!=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d')throw Error('binary');
const fixtures=JSON.parse(fs.readFileSync('fixtures.json')),reference=JSON.parse(fs.readFileSync('reference.json')),emitted=[];
for(let i=0;i<fixtures.length;i++){
 const f=fixtures[i],r=reference[i],file=path.resolve('owned-cases',f.id+'.xsh');
 if(f.id!==r.id||f.source!==r.source||f.source_sha256!==sha(f.source)||fs.readFileSync(file,'utf8')!==f.source)throw Error('source mismatch');
 const env={...process.env,XSH_PREPARED_CACHE:'off'};delete env.XSH_INTERNAL_TEST_FORCE_FRAMES;
 const v=spawnSync(xsh,[compiler+'/run_owned.xsh',file,'--ir'],{cwd:compiler,env,encoding:'utf8',timeout:10000,maxBuffer:4*1024*1024});
 if(v.status!==0||v.stderr||v.error)throw Error(f.id+' '+v.stderr);
 const raw=v.stdout,p=JSON.parse(raw);
 emitted.push({id:f.id,source_sha256:f.source_sha256,ir_sha256:sha(raw),raw,admitted:p.admitted,refusal:p.reason,reference_oracle:r.oracle,projectionExpectation:f.projectionExpectation});
}
fs.writeFileSync('control-ir.jsonl',emitted.map(x=>JSON.stringify(x)).join('\n')+'\n');
console.log(JSON.stringify({sources:emitted.length,admitted:emitted.filter(x=>x.admitted).length,refused:emitted.filter(x=>!x.admitted).map(x=>[x.id,x.refusal]),ir_sha256:sha(fs.readFileSync('control-ir.jsonl'))}));
