import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import {spawnSync} from 'node:child_process';
const src=path.resolve(process.argv[2]),xsh=path.resolve(process.argv[3]);
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const pins={
 pipeline:'803f4bbc6d75996a4d2a5af02c20f228bdd997ed2d75e0009acfa08d968533ec',
 schemas:'dffe3fb633caec3417c1ab7745bafd06085c61168876aa529f7143aaeee30b13',
 parser:'0dafad38b701a8c3e5c339446da433ba7919909019ce2dfec493acfad4fb5e89',
 control_parser:'4c365eb9ecc94d11367fb3ddb40b18d77207046098d414fb9f5fef6876bc730f',
 function_parser:'06e15edf20003028ad0b99391cd07cfc258ea4d276e2e01c6fdb9a791305e02f'
};
for(const [name,hash] of Object.entries(pins))if(sha(fs.readFileSync(src+'/'+name+'.xsh'))!==hash)throw Error('compiler pin '+name);
if(sha(fs.readFileSync(xsh))!=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d')throw Error('binary pin');
const prior=JSON.parse(fs.readFileSync('corpus-sources.json')),newRows=JSON.parse(fs.readFileSync('owned-reference/reference.json')).map(r=>({...r,corpus:'owned',source_sha256:sha(r.source)}));
const input=prior.concat(newRows),out=[];fs.mkdirSync('sources',{recursive:true});let admitted=0,refused=0,hold=0;
for(const r of input){const file=path.resolve('sources',r.id+'.xsh');if(sha(r.source)!==r.source_sha256)throw Error('source digest');fs.writeFileSync(file,r.source);if(r.oracle==='hold'){hold++;out.push({id:r.id,corpus:r.corpus,source_sha256:r.source_sha256,hold:true});continue;}
 const env={...process.env,XSH_PREPARED_CACHE:'off'};delete env.XSH_INTERNAL_TEST_FORCE_FRAMES;
 const v=spawnSync(xsh,[src+'/run_owned.xsh',file,'--ir'],{cwd:src,env,encoding:'utf8',timeout:20000,maxBuffer:8*1024*1024});
 if(v.status!==0||v.stderr||v.error)throw Error('compile observer '+r.id+' '+v.stderr+' '+v.error);
 const raw=v.stdout,program=JSON.parse(raw);if(program.admitted)admitted++;else refused++;
 out.push({id:r.id,corpus:r.corpus,source_sha256:r.source_sha256,ir_sha256:sha(raw),raw,program});
}
for(const [name,hash] of Object.entries(pins))if(sha(fs.readFileSync(src+'/'+name+'.xsh'))!==hash)throw Error('compiler changed '+name);
fs.writeFileSync('actual-ir.jsonl',out.map(({program,...r})=>JSON.stringify(r)).join('\n')+'\n');
console.log(JSON.stringify({input:input.length,admitted,refused,hold,functions:out.reduce((n,r)=>n+(r.program?.functions?.length||0),0),instructions:out.reduce((n,r)=>n+(r.program?.functions?.reduce((m,f)=>m+f.code.length,0)||0),0),archive_sha256:sha(fs.readFileSync('actual-ir.jsonl'))}));
