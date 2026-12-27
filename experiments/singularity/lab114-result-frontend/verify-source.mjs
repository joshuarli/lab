import fs from 'node:fs';import cp from 'node:child_process';import crypto from 'node:crypto';
const source=process.argv[2]||'/tmp/singularity-native-shared/baseline-source', file=source+'/core/tar.xsh';
const sha=data=>crypto.createHash('sha256').update(data).digest('hex');
const bytes=fs.readFileSync(file), lines=bytes.toString().split('\n');
const family=lines[5]+'\n'+lines.slice(91,105).join('\n')+'\n';
const pin=cp.execFileSync('git',['-C',source,'rev-parse','HEAD'],{encoding:'utf8'}).trim();
const blob=cp.execFileSync('git',['-C',source,'rev-parse','HEAD:core/tar.xsh'],{encoding:'utf8'}).trim();
if(pin!=='4201fdd5ccafb958839a81aa25558a671ed31d9c'||blob!=='b558da68f40a8ec26ba70ba407b0fe45bd3bfba0'||sha(bytes)!=='7a3c4433fc4d222660bd9210a8394b51a31325f953991c8bcd6906a2521fad42'||sha(family)!=='e2a0c39db77da1a82cbcdf0e783d2251bf155a4fa8808bf1f77bb7c4b0f41778')throw Error('source pin mismatch');
const cases=JSON.parse(fs.readFileSync('fixtures.json')),ref=JSON.parse(fs.readFileSync('reference.json'));
for(let i=0;i<cases.length;i++){const c=cases[i];if(!c.source.startsWith(family)||c.source!==ref[i].source||c.source!==fs.readFileSync('owned-cases/'+c.id+'.xsh','utf8'))throw Error('fixture source identity '+c.id)}
console.log(JSON.stringify({pin,blob,full_sha256:sha(bytes),family_sha256:sha(family),cases:cases.length,exact_prefix:cases.length,reference_sha256:sha(fs.readFileSync('reference.json'))}));
