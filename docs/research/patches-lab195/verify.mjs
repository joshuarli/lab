import fs from 'node:fs';
import {fixtures,baseCases} from './cases.mjs';
import {expected} from './oracle.mjs';
import {structural} from './structural.mjs';
import {ledger} from './ledger.mjs';
import {programA} from './program-a.mjs';
import {programB} from './program-b.mjs';
import {v6Ordinary,buildSource} from './v6-ordinary.mjs';
import {mutants as wrongModels} from './mutants.mjs';
const exact=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
let fail=0,ordinary=0,cancelled=0,masked=0,firstV6Failure=null,firstMismatch=null;
let matrices=0, actualV6=0;
const out=fs.createWriteStream('raw.jsonl');
const mutants=Object.keys(wrongModels);
const kills=Object.fromEntries(mutants.map(x=>[x,0]));
const earliest=Object.fromEntries(mutants.map(x=>[x,null]));
function ownedInvariants(q,r){
  const active=new Set(),ever=new Set(),closed=new Set();let captures=0;
  for(const row of r.trace){const [op,id,n]=row.split(':');const key=id+':'+n;
    if(op==='acquire'){if(ever.has(key))return false;ever.add(key);active.add(key);}
    if(op==='close'){if(!active.delete(key)||closed.has(key))return false;closed.add(key);}
    if(op==='revert'&&!active.has(key))return false;
    if(op==='capture')captures++;
  }
  return active.size===0&&closed.size===ever.size&&captures===r.captures.length&&r.captures.every(v=>v.kind!=='cancel')&& !r.row.includes('Cancel');
}
for(const c of fixtures()){
  const oracle=expected(c),a=structural(c,programA),b=ledger(c,programB(c));
  const same=exact(a,oracle)&&exact(b,oracle)&&ownedInvariants(c,a)&&ownedInvariants(c,b);
  matrices++; if(!same){fail++;firstMismatch??={c,oracle,a,b};}
  if(oracle.result.kind==='cancel')cancelled++;else ordinary++;
  if(oracle.trace.some(x=>x.startsWith('cancel:')&&x.includes('.during.close')))masked++;
  out.write(JSON.stringify({kind:'matrix',c,oracle,a,b,pass:same})+'\n');
  if(!c.pulses.length){
    const v=v6Ordinary(c);const projected={result:{...oracle.result,[oracle.result.kind==='success'?'value':'payload']:String(oracle.result.value??oracle.result.payload)},row:{labels:oracle.row,tails:[]},trace:oracle.trace};
    const compare=v.ok===true&&exact(v.result,projected.result)&&exact(v.row,projected.row)&&exact(v.trace,projected.trace);
    if(!compare){fail++;firstV6Failure??={c,v,projected,source:buildSource(c)};}
    actualV6++;out.write(JSON.stringify({kind:'v6',c,source:buildSource(c),v,projected,pass:compare})+'\n');
  }
  // All mutants are run on the same finite cohort; no hand-picked test until after freeze.
  for(const m of mutants){
    let differs=false, observed;
    try{observed=wrongModels[m](c,programB(c));differs=!exact(observed,oracle)||!ownedInvariants(c,observed);}catch(e){observed={reject:String(e)};differs=true;}
    if(differs){kills[m]++;earliest[m]??={c,observed,expected:oracle};}
  }
}
for(const m of mutants)if(kills[m]===0)fail++;
const totals={matrices,actualV6,ordinary,cancelled,masked,fail,kills,firstMismatch,firstV6Failure};
fs.writeFileSync('summary.json',JSON.stringify(totals,null,2)+'\n');
fs.writeFileSync('mutants.json',JSON.stringify(earliest,null,2)+'\n');
out.end();
console.log(JSON.stringify(totals));if(fail)process.exitCode=1;
