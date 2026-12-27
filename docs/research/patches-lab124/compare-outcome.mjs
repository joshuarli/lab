import {run} from "./inferred.mjs";
import {scheduler,reconciliation} from "./expanded.mjs";
function report(source,entry,label,diff=false){
 const r=run(source,entry);
 if(!r.ok)throw Error(JSON.stringify(r.diagnostic));
 const v=r.result;
 if(v.kind==="outcome")console.log([label,v.classification,v.label,v.payload].join("|"));
 else console.log(diff?[label,"ok",v.value.same,v.value.changes.join(",")].join("|"):[label,"ok",v.value.join(",")].join("|"));
}
report(scheduler,"main","schedule");report(scheduler,"invalid","invalid");report(scheduler,"stopped","stopped");report(scheduler,"none","empty-plan");
report(reconciliation,"main","reconcile",true);report(reconciliation,"conflict","conflict",true);report(reconciliation,"none","empty-diff",true);
