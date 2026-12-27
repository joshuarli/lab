const integerFields=o=>Object.fromEntries(Object.entries(o).map(([k,v])=>[k,typeof v==="number"?String(v):v]));
const transfer=(label,payload,trace)=>({kind:"outcome",label,payload:integerFields(payload),trace});
export function one(catalog,q){
 const trace=["lookup:"+q.key],matches=catalog.filter(e=>e.key===q.key);
 if(matches.length===0)return transfer("Catalog.Missing",{key:q.key},trace);
 if(matches.length>1)return transfer("Catalog.Ambiguous",{key:q.key,count:matches.length},trace);
 const e=matches[0];trace.push("read:"+q.key);
 if(q.attempt<e.readyAfter)return transfer("Read.Unavailable",{key:q.key,attempt:q.attempt,readyAfter:e.readyAfter},trace);
 if(q.revision!==e.revision)return transfer("Read.Stale",{key:q.key,requested:q.revision,actual:e.revision},trace);
 trace.push("verify:"+q.key);
 if(q.size!==e.size)return transfer("Verify.Size",{key:q.key,expected:q.size,actual:e.size},trace);
 if(q.digest!==e.digest)return transfer("Verify.Digest",{key:q.key,expected:q.digest,actual:e.digest},trace);
 trace.push("plan:"+q.key);
 if(q.current>e.revision)return transfer("Plan.Conflict",{key:q.key,current:q.current,target:e.revision},trace);
 if(q.current===e.revision)return transfer("Plan.Already",{key:q.key,revision:e.revision},trace);
 return {kind:"success",value:integerFields({key:q.key,current:q.current,target:e.revision}),trace};
}
function report(r){
 const make=(status,key,n=0,m=0,s="",t="")=>({status,key,n:String(n),m:String(m),s,t});
 if(r.kind==="success")return make("change",r.value.key,r.value.current,r.value.target);
 const p=r.payload;
 switch(r.label){
  case "Catalog.Missing":return make("missing",p.key);
  case "Catalog.Ambiguous":return make("duplicate",p.key,p.count);
  case "Read.Unavailable":return Number(p.attempt)<2?make("retry",p.key,Number(p.attempt)+1,p.readyAfter):make("defer",p.key,p.attempt,p.readyAfter);
  case "Read.Stale":return make("stale",p.key,p.requested,p.actual);
  case "Verify.Size":return make("size",p.key,p.expected,p.actual);
  case "Verify.Digest":return make("digest",p.key,0,0,p.expected,p.actual);
  case "Plan.Conflict":return make("conflict",p.key,p.current,p.target);
  case "Plan.Already":return make("current",p.key,p.revision,p.revision);
 }
 throw Error("oracle label");
}
export function oracle(f,mode="collect"){
 const observed=f.requests.map(q=>one(f.catalog,q)),trace=observed.flatMap(r=>r.trace);
 const plain=observed.map(({trace,...r})=>r);
 if(mode==="replay"){
  const first=plain.find(r=>r.kind==="outcome");
  return {result:first??{kind:"success",value:plain.map(r=>r.value)},trace};
 }
 return {result:{kind:"success",value:{stored:plain.map(result=>({kind:"captured",result})),reports:observed.map(report)}},trace};
}
export function wire(id,reports,trace){
 return id+"|"+reports.map(p=>[p.status,p.key,p.n,p.m,p.s,p.t].join(":")).join(",")+"|"+trace.join(",");
}
