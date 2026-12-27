// Exact frozen source identity proof independent of candidate parser.
import fs from 'node:fs';import {createHash} from 'node:crypto';
const sha=s=>createHash('sha256').update(s).digest('hex');
const library=fs.readFileSync('wc-family.xsh','utf8'),fixtures=JSON.parse(fs.readFileSync('fixtures.json','utf8')),reference=JSON.parse(fs.readFileSync('reference.json','utf8'));
if(sha(library)!=='29d0697aeec1175ab146cdb5e024328812e98ff8eb55ddad50e3d18d186b50fd')throw Error('library hash');
if(fixtures.length!==reference.length)throw Error('reference count');
for(let i=0;i<fixtures.length;i++){
 const f=fixtures[i],r=reference[i],actual=fs.readFileSync('owned-cases/'+f.id+'.xsh','utf8');
 if(!f.source.startsWith(library+'\n')||sha(f.source)!==f.sha256||r.source!==f.source||actual!==f.source||r.sha256!==f.sha256||r.id!==f.id)throw Error('identity mismatch '+f.id);
}
console.log(JSON.stringify({fixtures:fixtures.length,exactLibraryPrefix:fixtures.length,exactOwnedSourceFiles:fixtures.length,exactReferenceSources:reference.length,librarySha:sha(library)}));
