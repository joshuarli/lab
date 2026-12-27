type Job={key:string,current:number,target:number,blocked:boolean};
type Choice={tag:"change",text:string}|{tag:"current"|"deferred",job:Job}|{tag:"invalid"|"stopped",key:string};
type Plan={tag:"ok",decisions:string[]}|{tag:"fail"|"cancel",label:string,key:string};
function inspect(j:Job):Choice {
 if(j.target<0)return {tag:"invalid",key:j.key};
 if(j.current===j.target)return {tag:"current",job:j};
 if(j.blocked)return {tag:"deferred",job:j};
 if(j.target===99)return {tag:"stopped",key:j.key};
 return {tag:"change",text:"change:"+j.key};
}
function plan(rows:Job[]):Plan{
 const decisions:string[]=[];
 for(const j of rows){
  const c=inspect(j);
  switch(c.tag){
   case "change":decisions.push(c.text);break;
   case "current":case "deferred":decisions.push(c.tag+":"+c.job.key);break;
   case "invalid":return {tag:"fail",label:"Plan.Invalid",key:c.key};
   case "stopped":return {tag:"cancel",label:"Plan.Stopped",key:c.key};
  }
 }
 return {tag:"ok",decisions};
}
type Entry={key:string,expected:number,seen:number,desired:number};
type Difference={tag:"edit",text:string}|{tag:"same",entry:Entry}|{tag:"conflict",key:string};
type Reconciliation={tag:"ok",same:number,changes:string[]}|{tag:"fail",label:string,key:string};
function diff(e:Entry):Difference {
 if(e.expected!==e.seen)return {tag:"conflict",key:e.key};
 if(e.seen===e.desired)return {tag:"same",entry:e};
 return {tag:"edit",text:"edit:"+e.key};
}
function reconcile(rows:Entry[]):Reconciliation{
 let same=0;const changes:string[]=[];
 for(const e of rows){
  const d=diff(e);
  switch(d.tag){case "same":same++;break;case "edit":changes.push(d.text);break;
   case "conflict":return {tag:"fail",label:"Diff.Conflict",key:d.key};}
 }
 return {tag:"ok",same,changes};
}
const job=(key:string,current:number,target:number,blocked:boolean):Job=>({key,current,target,blocked});
const jobs=[job("a",1,1,false),job("b",1,2,false),job("c",1,2,true),job("d",4,4,true),
 job("e",2,3,false),job("f",0,1,true),job("g",0,0,false),job("h",9,8,false)];
const bad=job("i",0,-1,false),stop=job("j",0,99,false);
function showPlan(label:string,r:Plan){console.log(r.tag==="ok"?label+"|ok|"+r.decisions.join(","):label+"|"+r.tag+"|"+r.label+"|"+r.key);}
showPlan("schedule",plan(jobs));showPlan("invalid",plan([jobs[0],bad,stop]));showPlan("stopped",plan([jobs[0],stop,bad]));showPlan("empty-plan",plan([]));
const ent=(key:string,expected:number,seen:number,desired:number):Entry=>({key,expected,seen,desired});
const entries=[ent("a",1,1,1),ent("b",3,3,4),ent("a",5,5,5),ent("c",2,2,7),ent("d",0,0,0),ent("b",8,8,9),ent("e",2,2,2),ent("f",3,3,2)];
const conflicts=[entries[0],entries[1],ent("c",9,2,7),ent("d",5,0,1)];
function showDiff(label:string,r:Reconciliation){console.log(r.tag==="ok"?label+"|ok|"+r.same+"|"+r.changes.join(","):label+"|"+r.tag+"|"+r.label+"|"+r.key);}
showDiff("reconcile",reconcile(entries));showDiff("conflict",reconcile(conflicts));showDiff("empty-diff",reconcile([]));
