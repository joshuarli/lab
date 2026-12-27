// Independent Kahn indegree oracle with immutable input and local reference state.
export function oracle({jobs,policy}){
 const trace=[];
 const stop=(label,payload,classification="fail")=>({kind:"outcome",label,payload,classification,trace:[...trace]});
 const counts=new Map();for(const j of jobs)counts.set(j.key,(counts.get(j.key)??0)+1);
 for(const j of jobs){
  if(counts.get(j.key)>1)return stop("Graph.Duplicate",j.key);
  if(j.target<0)return stop("Graph.Negative",j.key);
  for(const d of j.needs){
   if(d===j.key)return stop("Graph.Self",j.key+":"+d);
   if(!counts.has(d))return stop("Graph.Missing",j.key+":"+d);
   if(j.needs.filter(x=>x===d).length>1)return stop("Graph.DuplicateDep",j.key+":"+d);
  }
 }
 const index=new Map(jobs.map((j,i)=>[j.key,i]));
 const indegree=new Map(jobs.map(j=>[j.key,j.needs.length]));
 const outgoing=new Map(jobs.map(j=>[j.key,[]]));
 for(const j of jobs)for(const d of j.needs)outgoing.get(d).push(j.key);
 const consumed=new Set(),waves=[];
 let ready=jobs.filter(j=>indegree.get(j.key)===0).map(j=>j.key);
 while(ready.length){
  ready.sort((a,b)=>index.get(a)-index.get(b));waves.push(ready.map(k=>jobs[index.get(k)]));
  const next=[];
  for(const k of ready){consumed.add(k);for(const x of outgoing.get(k)){indegree.set(x,indegree.get(x)-1);if(indegree.get(x)===0)next.push(x);}}
  ready=next;
 }
 if(consumed.size!==jobs.length)return stop("Graph.Cycle",jobs.filter(j=>!consumed.has(j.key)).map(j=>j.key));
 const completed=new Set(),decisions=[];
 for(let wave=0;wave<waves.length;wave++)for(const j of waves[wave]){
  trace.push("visit:"+j.key);
  let status;
  if(j.needs.some(d=>!completed.has(d)))status="blocked";
  else if(j.hold){status="held";if(policy)trace.push("held:"+j.key);}
  else if(j.current===j.target)status="current";
  else if(j.target===99){if(!policy)trace.push("halt:"+j.key);trace.push("end:"+j.key);return stop("Job.Stop",j.key,"cancel");}
  else status="change";
  trace.push("end:"+j.key);
  decisions.push({key:j.key,status,wave:String(wave)});
  if(status==="current"||status==="change")completed.add(j.key);
 }
 return {kind:"success",value:decisions,trace};
}
export function wire(id,r){
 const body=r.kind==="success"?"ok|"+r.value.map(d=>d.wave+":"+d.key+":"+d.status).join(","):
 "transfer|"+r.label+"|"+(Array.isArray(r.payload)?r.payload.join(","):r.payload)+"|"+r.classification;
 return id+"|"+body+"|"+r.trace.join(",");
}
