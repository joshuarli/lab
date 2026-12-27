import fs from 'node:fs';import cp from 'node:child_process';import crypto from 'node:crypto';
const checkout=process.argv[2]||'/tmp/singularity-native-shared/baseline-source';
const bytes=fs.readFileSync(checkout+'/core/tr.xsh'),lines=bytes.toString().split('\n');
const family=lines[5]+'\n'+lines.slice(76,80).join('\n')+'\n';
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const commit=cp.execFileSync('git',['-C',checkout,'rev-parse','HEAD'],{encoding:'utf8'}).trim();
const blob=cp.execFileSync('git',['-C',checkout,'rev-parse','HEAD:core/tr.xsh'],{encoding:'utf8'}).trim();
if(commit!=='4201fdd5ccafb958839a81aa25558a671ed31d9c'||blob!=='05760f4bd72a766a36ace95608f92269b264c308'||sha(bytes)!=='9d464044d282178e4388831e3a7ee78c6e4fb3c56b325c6471528dd701e36137'||sha(family)!=='6f60f52ea1097a9ad74e96fd95e4790f5e18c120ef46ec629572291ccf8084b4'||fs.readFileSync('count-family.xsh','utf8')!==family)throw Error("pinned source mismatch");
let actual=0;
for(const [path,refp,dir] of [['fixtures.json','reference.json','owned-cases'],['supplemental-fixtures.json','supplemental/reference.json','supplemental/owned-cases'],['payload-controls/fixtures.json','payload-controls/reference.json','payload-controls/owned-cases']]){
 const rows=JSON.parse(fs.readFileSync(path)),ref=JSON.parse(fs.readFileSync(refp));if(rows.length!==ref.length)throw Error("count mismatch");
 for(let i=0;i<rows.length;i++){const r=rows[i];if(r.actual){actual++;if(!r.source.startsWith(family))throw Error('source body rewrite: '+r.id);}if(r.source!==ref[i].source||r.source!==fs.readFileSync(dir+'/'+r.id+'.xsh','utf8'))throw Error('source mismatch: '+r.id);}
 console.log(JSON.stringify({path,rows:rows.length,fixture_sha:sha(fs.readFileSync(path)),reference_sha:sha(fs.readFileSync(refp)),actual_count:rows.filter(x=>x.actual).length}));
}
console.log(JSON.stringify({commit,blob,full_sha:sha(bytes),family_sha:sha(family),actual}));
