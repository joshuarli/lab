// Frozen deliberate wrong model file transformations, one isolated temporary module pair each.
import fs from 'node:fs';
import path from 'node:path';
const base=fs.readFileSync(new URL('./candidate/base.mjs',import.meta.url),'utf8');
const inf=fs.readFileSync(new URL('./candidate/inferred.mjs',import.meta.url),'utf8');
const edits={
 'firstGuard':['inferred','for(const label of arm.labels)row=row.union(a.row.guard(label,b.row));','row=row.union(a.row.guard(arm.labels[0],b.row));'],
 'unconditionalGuard':['inferred','for(const label of arm.labels)row=row.union(a.row.guard(label,b.row));','row=row.union(b.row);'],
 'firstMember':['base','a.labels.includes(r.label)','a.labels[0]===r.label'],
 'firstWitness':['base','scope.set(arm.witness,r.label)','scope.set(arm.witness,arm.labels[0])'],
 'dropResidual':['inferred','let type=a.type,row=a.row.minus(labels);','let type=a.type,row=Row.empty();'],
 'skipPayloadCheck':['base','if(type&&!same(type,decl.type))fail("T_GROUP_PAYLOAD","group payload types differ",pos);',''],
 'ignoreOverlap':['inferred',';uniq(labels,e.pos,"T_DUP_ARM");',';'],
 'skipPossible':['base','if(!bodyRow.may(name))fail("T_UNUSED_ARM","outcome absent"+(concise?"":" "+name),pos);','']
};
export const wrong={};
for(const [name,[mod,a,b]] of Object.entries(edits)){
 const pair={base,inferred:inf}; if(pair[mod].split(a).length!==2)throw Error('nonunique mutation '+name);
 pair[mod]=pair[mod].replace(a,b);const dir=path.join('wrong-models',name);fs.mkdirSync(dir,{recursive:true});
 fs.writeFileSync(path.join(dir,'base.mjs'),pair.base);fs.writeFileSync(path.join(dir,'inferred.mjs'),pair.inferred);
 wrong[name]=(await import('./'+dir+'/inferred.mjs')).run;
}
