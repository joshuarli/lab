// Independent imperative interpretation; no candidate functions or evaluator.
const numberText=o=>Object.fromEntries(Object.entries(o).map(([k,v])=>[k,typeof v==="number"?String(v):v]));
export function oracle(q){
 const trace=[];
 const raise=(label,payload)=>({kind:"outcome",label,payload:numberText(payload)});
 let r=raise("Route.Empty",{key:q.key,target:q.target});
 for(let i=0;i<q.snapshots.length;i++){
  const s=q.snapshots[i];if(i)trace.push("retry:"+q.key);
  trace.push("inspect:"+q.key+":"+s.id);
  if(s.stop)r=raise("Control.Stop",{key:q.key,id:s.id});
  else if(!s.valid||s.seen<0)r=raise("Fault.Invalid",{key:q.key,id:s.id,seen:s.seen});
  else if(s.seen===q.target)r=raise("Route.Current",{key:q.key,id:s.id,seen:s.seen,target:q.target});
  else if(s.seen>q.target)r=raise("Route.Ahead",{key:q.key,id:s.id,seen:s.seen,target:q.target});
  else if(s.quota<1)r=raise("Route.Busy",{key:q.key,id:s.id,quota:s.quota});
  else{trace.push("plan:"+q.key+":"+s.id);r={kind:"success",value:numberText({key:q.key,id:s.id,seen:s.seen,target:q.target})};}
  if(r.label==="Control.Stop"||r.label==="Fault.Invalid")trace.push("attempt-revert:"+q.key+":"+s.id);
  trace.push("attempt-close:"+q.key+":"+s.id);
  if(r.label!=="Route.Busy")break;
 }
 if(r.label==="Control.Stop"||r.label==="Fault.Invalid"||(q.strict&&r.label==="Route.Busy"))trace.push("outer-revert:"+q.key);
 trace.push("outer-close:"+q.key);
 const p=r.kind==="success"?r.value:r.payload;
 const status=({ "Route.Current":"current","Route.Ahead":"ahead","Route.Busy":q.strict?"busy-failure":"busy-defer","Route.Empty":"empty","Fault.Invalid":"invalid","Control.Stop":"stop"})[r.label]??"change";
 const report={status,key:p.key,id:p.id??"",seen:p.seen??"0",target:p.target??"0",quota:p.quota??"0"};
 return {ok:true,result:{kind:"success",value:{stored:{kind:"captured",result:r},report}},row:{labels:[],tails:[]},trace};
}
export function wire(q,actual){
 const r=actual.result.value.report;
 return [q.key,r.status,r.key,r.id,r.seen,r.target,r.quota,actual.trace.join(",")].join("|");
}
