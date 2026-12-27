import fs from 'node:fs';
import {run,analyze} from './v6/inferred.mjs';
const fixtures=JSON.parse(fs.readFileSync('fixtures.json','utf8'));
const expected=fs.readFileSync('expected.jsonl','utf8').trim().split('\n').map(JSON.parse);
const core=fs.readFileSync('resolver.outcome','utf8'),adapter=fs.readFileSync('report.outcome','utf8');
const normal=core+adapter;
const eq=(a,b)=>JSON.stringify(norm(a))===JSON.stringify(norm(b));
function norm(x){return Array.isArray(x)?x.map(norm):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;}
const row=labels=>({labels:[...labels].sort(),tails:[]});
const local=['Reject.Missing','Reject.Range','Reject.Required'];const branch=[...local,'Reject.Root'];const all=[...branch,'Input.Bad'];
const literal=(v,empty='')=>typeof v==='string'?JSON.stringify(v):typeof v==='number'||typeof v==='boolean'?String(v):Array.isArray(v)?(v.length?'['+v.map(x=>literal(x)).join(',')+']':'empty<'+empty+'>'):'#{'+Object.entries(v).map(([k,x])=>k+':'+literal(x,k==='entries'?'Entry':k==='deps'?'Edge':'' )).join(',')+'}';
const entry=(q,mode)=>'\nfn main(){'+mode+'('+literal(q)+')}\n';
const wires=[],counts={},mutants={},firstFailures={};let checks=0,fail=0;
const fd=fs.openSync('v6-raw.jsonl','w');
function check(kind,name,a,b){const pass=eq(a,b);counts[kind]??={total:0,passed:0};counts[kind].total++;checks++;if(pass)counts[kind].passed++;else{fail++;firstFailures[kind]??={name,actual:a,expected:b};}fs.writeSync(fd,JSON.stringify({kind,name,pass,actual:a,expected:b})+'\n');return pass;}
function expectedRaw(e){return {ok:true,result:e.result,row:row(all),trace:e.trace};}
function expectedReport(e){return {ok:true,result:{kind:'success',value:{stored:{kind:'captured',result:e.result},report:e.report}},row:row([]),trace:e.trace};}
for(let i=0;i<fixtures.length;i++){
 const q=fixtures[i],e=expected[i];if(q.id!==e.id)throw Error('fixture identity');
 check('raw',q.id,run(core+entry(q,'resolve')),expectedRaw(e));
 const got=run(normal+entry(q,'report'));
 check('report',q.id,got,expectedReport(e));
 if(got.ok&&got.result.kind==='success'){const r=got.result.value.report;wires.push([q.id,r.kind,r.label,r.words.join(','),r.nums.join(','),r.flags.join(','),got.trace.join(',')].join('|'));}
 else wires.push(q.id+'|DIAGNOSTIC');
}
const fullWire=wires.join('\n')+'\n';fs.writeFileSync('v6-wire.out',fullWire);
check('wire','all fixtures',fullWire,fs.readFileSync('expected.txt','utf8'));
const staticAnalysis=analyze(normal);
for(const [f,r] of [['attemptC',local],['attemptB',local],['attemptA',branch],['resolve',all],['report',[]]])check('static',f,staticAnalysis.ok?staticAnalysis.signatures[f].row:staticAnalysis,row(r));
fs.writeFileSync('v6-static.json',JSON.stringify(staticAnalysis,null,2)+'\n');
// Mutants are independent deliberate changes to the fixed authored baseline, not proposed features.
const edits={
 'last-conflict':[['if succeeded(next,pkg,n) {#{held:next,done:true}} else {state}','if succeeded(next,pkg,n) {#{held:next,done:true}} else {#{held:next,done:false}}']],
 'reverse-order':[['f(2)','f(1)'],['succeeded(first,pkg,2)','succeeded(first,pkg,1)'],['"C",[1,0]','"C",[2,0]'],['"B",[1,0]','"B",[2,0]'],['"A",[1]','"A",[2]']],
 'optional-required':[['if d.optional {note("omit:"','if false {note("omit:"']],
 'skip-rollback':[['{note("rollback:C:"+vt(v))}','{unit}']],
 'duplicate-branch':[['let next=capture(fun(){f(n)});','let discarded=capture(fun(){f(n)});let next=capture(fun(){f(n)});']],
 'payload-corruption':[['ownerVersion:owner.v,target:target.pkg,v:target.v','ownerVersion:1,target:target.pkg,v:target.v']],
 'reorder-parents':[['let ac=checkEdges(a,c);\n  let bc=checkEdges(b,c);','let bc=checkEdges(b,c);\n  let ac=checkEdges(a,c);']],
 'skip-input-validation':[['let checked=validate(q);','']],
 'skip-close':[['always {note("close:B:"+vt(v))}','always {unit}']]
};
// Frozen directed cohort: first 12 generated cases plus all 20 special cases.
const cohort=[...fixtures.slice(0,12),...fixtures.slice(-20)];
const witnesses={};
for(const [m,replacements] of Object.entries(edits)){
 let src=core;for(const [a,b] of replacements){if(src.split(a).length!==2)throw Error('mutation selector '+m);src=src.replace(a,b);}
 let killed=0,first=null;
 for(const q of cohort){const e=expected.find(x=>x.id===q.id),actual=run(src+entry(q,'resolve')),want=expectedRaw(e);if(!eq(actual,want)){killed++;first??={id:q.id,actual,want};}}
 mutants[m]=killed;witnesses[m]=first;check('mutant',m,killed>0,true);
}
fs.closeSync(fd);
const sizes={core:Buffer.byteLength(core),adapter:Buffer.byteLength(adapter),full:Buffer.byteLength(normal)};
const summary={fixtures:fixtures.length,checks,fail,counts,mutants,sizes,firstFailures};
fs.writeFileSync('v6-summary.json',JSON.stringify(summary,null,2)+'\n');fs.writeFileSync('v6-mutants.json',JSON.stringify(witnesses,null,2)+'\n');console.log(JSON.stringify(summary));if(fail)process.exitCode=1;
