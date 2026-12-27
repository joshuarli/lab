import fs from 'node:fs';import crypto from 'node:crypto';import path from 'node:path';
const sha=x=>crypto.createHash('sha256').update(x).digest('hex'),read=f=>JSON.parse(fs.readFileSync(f,'utf8'));
const source=path.resolve(process.argv[2]||'../singularity-lab123-schemas'),xsh=path.resolve(process.argv[3]||'../singularity-mir-trancheA-cases-4201fdd5/release4201-bin/xsh');
const frozen=read('corpus-sources.json'),own=read('owned-fixtures.json'),ref=read('owned-reference/reference.json'),emitted=fs.readFileSync('actual-ir.jsonl','utf8').trim().split('\n').map(JSON.parse);
if(frozen.length!==140||own.length!==10||ref.length!==10||emitted.length!==150)throw Error('counts');
for(let i=0;i<own.length;i++){if(own[i].source!==ref[i].source||own[i].source_sha256!==sha(ref[i].source)||ref[i].oracle!=='success'||ref[i].reference_stdout!==own[i].expected||!ref[i].raw_equal)throw Error('owned frozen reference '+own[i].id);}
const all=frozen.concat(own);
for(let i=0;i<all.length;i++){const x=all[i],e=emitted[i];if(x.id!==e.id||sha(x.source)!==e.source_sha256||sha(x.source)!==x.source_sha256||fs.readFileSync('sources/'+x.id+'.xsh','utf8')!==x.source||sha(e.raw)!==e.ir_sha256||!JSON.parse(e.raw).admitted)throw Error('source/IR identity '+x.id);}
const manifest=fs.readFileSync(source+'/manifest.txt','utf8').trim().split('\n');
const srcFiles=['pipeline.xsh','schemas.xsh','parser.xsh','control_parser.xsh','function_parser.xsh','lexer.xsh','numeric.xsh','run_owned.xsh'];
for(const name of srcFiles){const row=manifest.find(x=>x.endsWith('  '+name));if(!row||row.split('  ')[0]!==sha(fs.readFileSync(source+'/'+name)))throw Error('compiler archived identity '+name);}
const binary=sha(fs.readFileSync(xsh));if(binary!=='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d')throw Error('reference binary');
console.log(JSON.stringify({prior:frozen.length,owned:own.length,actualOwnedReferenceRoutes:ref.length*2,emitted:emitted.length,binary,compiler:srcFiles.map(name=>({name,sha256:sha(fs.readFileSync(source+'/'+name))})),frozenSources:sha(fs.readFileSync('corpus-sources.json')),ownedSources:sha(fs.readFileSync('owned-fixtures.json')),rawIR:sha(fs.readFileSync('actual-ir.jsonl'))}));
