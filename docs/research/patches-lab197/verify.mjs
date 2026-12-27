import fs from 'node:fs';
import {run as oldRun,analyze as oldAnalyze} from './v6/inferred.mjs';
import {run as candidateRun,analyze as candidateAnalyze} from './candidate/inferred.mjs';
import {graphBase,historical,factoredReport,groupedReport,input,singleGeneric,groupGeneric,callbacks,genericCases,recordControl,refusals} from './programs.mjs';
import {oracle as graphOracle,wire as graphWire} from './graph/oracle.mjs';
import {programs as catalogPrograms,entry as catalogEntry,labels as catalogLabels} from './catalog/model.mjs';
import {oracle as catalogOracle,wire as catalogWire} from './catalog/oracle.mjs';
import {oracle as genericOracle} from './generic-oracle.mjs';
import {wrong} from './mutations.mjs';
const graphs=JSON.parse(fs.readFileSync('graph/fixtures.json','utf8')),catalogs=JSON.parse(fs.readFileSync('catalog/fixtures.json','utf8'));
const norm=x=>Array.isArray(x)?x.map(norm):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;
const eq=(a,b)=>JSON.stringify(norm(a))===JSON.stringify(norm(b));
const row=labels=>({labels:[...labels].sort(),tails:[]});
const graphRow=row(['Graph.Cycle','Graph.Duplicate','Graph.DuplicateDep','Graph.Missing','Graph.Negative','Graph.Self','Job.Stop']);
let checks=0,fail=0;const counts={},firstFailures={};
const fd=fs.openSync('raw.jsonl','w');
function check(kind,name,actual,expected){
 const pass=eq(actual,expected);counts[kind]??={total:0,passed:0};counts[kind].total++;checks++;
 if(pass)counts[kind].passed++;else{fail++;firstFailures[kind]??={name,actual,expected};}
 fs.writeSync(fd,JSON.stringify({kind,name,pass,actual,expected})+'\n');return pass;
}
function outcome(w){return w.kind==='success'?{kind:w.kind,value:w.value}:{kind:w.kind,label:w.label,payload:w.payload};}
function referenceReport(w){const v=w.kind==='success'?{kind:'ok',label:'',payload:[],classification:'',decisions:w.value}:{kind:'transfer',label:w.label,payload:Array.isArray(w.payload)?w.payload:[w.payload],classification:w.classification,decisions:[]};return {ok:true,result:{kind:'success',value:v},row:row([]),trace:w.trace};}
function reportWire(f,r){if(!r.ok||r.result.kind!=='success')return 'DIAGNOSTIC';const v=r.result.value;return graphWire(f.id,v.kind==='ok'?{kind:'success',value:v.decisions,trace:r.trace}:{kind:'outcome',label:v.label,payload:v.payload,classification:v.classification,trace:r.trace});}
const graphWires={historical:[],factored:[],grouped:[]};
for(const f of graphs){
 const wanted=graphOracle(f); const raw={ok:true,result:outcome(wanted),row:graphRow,trace:wanted.trace};
 // Actual V6 untouched baseline and candidate unchanged-old-syntax regression.
 check('graphRaw','old '+f.id,oldRun(graphBase+input(f)),raw);
 check('graphRaw','candidate '+f.id,candidateRun(graphBase+input(f)),raw);
 for(const [name,runner,adapter] of [['historical',oldRun,historical],['factored',oldRun,factoredReport],['grouped',candidateRun,groupedReport]]){
  const r=runner(graphBase+adapter+input(f,true));check('graphReport',name+' '+f.id,r,referenceReport(wanted));
  graphWires[name].push(reportWire(f,r));
 }
}
for(const [name,wires] of Object.entries(graphWires)){
 const out=wires.join('\n')+'\n';fs.writeFileSync('graph-'+name+'.out',out);check('graphWire',name,out,fs.readFileSync('graph/expected.txt','utf8'));
}
// Unchanged heterogeneous catalog and latent captured-row regression: real existing V6
// comparator, not artificially grouped where payload types differ.
for(const f of catalogs)for(const mode of ['collect','replay']){
 const oracle=catalogOracle(f,mode); const want={ok:true,result:oracle.result,row:row(mode==='collect'?[]:catalogLabels),trace:oracle.trace};
 const src=catalogPrograms.precise+catalogEntry(f,mode);
 check('catalog','old '+f.id+' '+mode,oldRun(src),want);
 check('catalog','candidate '+f.id+' '+mode,candidateRun(src),want);
}
for(const name of ['precise','broad'])check('catalogStatic',name,candidateAnalyze(catalogPrograms[name]),oldAnalyze(catalogPrograms[name]));
// Generic body uses arbitrary callback row. Exact closed instances require subtract
// all grouped labels, retain unrelated C, and guard handler row by A OR B.
for(const c of genericCases()){
 const suffix=callbacks(c.f,c.g)+`fn main(){${c.mode}(f,g,${c.n})}`;const want=genericOracle(c);
 check('generic','old '+JSON.stringify(c),oldRun(singleGeneric+suffix),want);
 check('generic','group '+JSON.stringify(c),candidateRun(groupGeneric+suffix),want);
}
// Compare complete public inferred schemes, not only executed rows.
const s=oldAnalyze(singleGeneric),g=candidateAnalyze(groupGeneric);
check('genericStatic','scheme equality',g,s);
check('record','matching concrete record payload identity',candidateRun(recordControl),{ok:true,result:{kind:'success',value:['Rec.A:a','Rec.B:b']},row:row([]),trace:[]});
function refusalCode(run,src,code){const r=run(src);return r.ok?{accepted:r}:code===null?r.diagnostic.code.startsWith('P_')?'parser-refused':r.diagnostic.code:r.diagnostic.code;}
for(const [name,src,code] of refusals)check('refusal',name,refusalCode(candidateRun,src,code),code??'parser-refused');
const oldRefusals=[
 ['singleton-unknown','outcome E.A Text; fn main(){handle {raise E.A("x")} with {E.Z(p)=>{p};}}'],
 ['singleton-duplicate','outcome E.A Text; fn main(){handle {raise E.A("x")} with {E.A(p)=>{p}; E.A(p)=>{p};}}'],
 ['singleton-absent','outcome E.A Text; outcome E.B Text; fn main(){handle {raise E.A("x")} with {E.B(p)=>{p};}}']
];for(const [name,src] of oldRefusals)check('oldRefusal',name,candidateRun(src),oldRun(src));
// 128 closed direct instances per mutant (same pre-registered subset, not post-hoc),
// plus all negative controls; detect exact semantic mismatch/refusal.
const kills={},firstMutants={};
for(const [name,run] of Object.entries(wrong)){
 kills[name]=0;
 for(const c of genericCases().filter(q=>q.mode==='dispatch')){
  const src=groupGeneric+callbacks(c.f,c.g)+`fn main(){dispatch(f,g,${c.n})}`;const got=run(src),want=genericOracle(c);
  if(!eq(got,want)){kills[name]++;firstMutants[name]??={c,got,want};}
 }
 for(const [nameRef,src,code] of refusals){const got=refusalCode(run,src,code),want=code??'parser-refused';if(!eq(got,want)){kills[name]++;firstMutants[name]??={nameRef,got,want};}}
 check('mutant',name,kills[name]>0,true);
}
fs.closeSync(fd);
const sizes={};for(const [k,x] of Object.entries({graphBase,historical,factoredReport,groupedReport,fullHistorical:graphBase+historical,fullFactored:graphBase+factoredReport,fullGrouped:graphBase+groupedReport,singleGeneric,groupGeneric}))sizes[k]={bytes:Buffer.byteLength(x),words:x.trim().split(/\s+/).length};
fs.writeFileSync('authored-baseline.outcome',graphBase+factoredReport);fs.writeFileSync('authored-candidate.outcome',graphBase+groupedReport);
const summary={checks,fail,counts,graphs:graphs.length,catalogs:catalogs.length,generic:genericCases().length,kills,sizes,firstFailures};
fs.writeFileSync('summary.json',JSON.stringify(summary,null,2)+'\n');fs.writeFileSync('first-mutants.json',JSON.stringify(firstMutants,null,2)+'\n');console.log(JSON.stringify(summary));if(fail)process.exitCode=1;
