// Shared pure source. Scope implementation substituted only at designated seam.
const types=`
type Job={key:Text,needs:[Text],current:Int,target:Int,hold:Bool};
type Decision={key:Text,status:Text,wave:Int};
type Topo={done:[Text],waves:[[Job]],remaining:[Job]};
type State={done:[Text],decisions:[Decision],wave:Int};
`;
const declarations=`
outcome Graph.Duplicate Text;
outcome Graph.Negative Text;
outcome Graph.Self Text;
outcome Graph.Missing Text;
outcome Graph.DuplicateDep Text;
outcome Graph.Cycle [Text];
outcome Job.Blocked Text;
outcome Job.Held Text;
outcome Job.Current Text;
outcome Job.Stop Text;
`;
const common=`
fn contains(items:[Text],key:Text){fold(items,false,fun(found,x){found || x==key})}
fn countText(items:[Text],key:Text){fold(items,0,fun(n,x){if x==key {n+1} else {n}})}
fn keys(items:[Job]){map(items,fun(j:Job){j.key})}
fn allDone(items:[Text],done:[Text]){fold(items,true,fun(ready,x){ready && contains(done,x)})}
fn checkDep(j:Job,d:Text,known:[Text]){
 if d==j.key {raise Graph.Self(j.key+":"+d)} else {
  if !contains(known,d) {raise Graph.Missing(j.key+":"+d)} else {
   if countText(j.needs,d)>1 {raise Graph.DuplicateDep(j.key+":"+d)} else {unit}
  }
 }
}
fn checkJob(j:Job,known:[Text]){
 if countText(known,j.key)>1 {raise Graph.Duplicate(j.key)} else {
  if j.target<0 {raise Graph.Negative(j.key)} else {
   fold(j.needs,unit,fun(ignored,d){checkDep(j,d,known)})
  }
 }
}
fn validate(jobs:[Job]){
 let known=keys(jobs);
 fold(jobs,unit,fun(ignored,j:Job){checkJob(j,known)})
}
fn waveStep(s:Topo,unused:Job){
 let ready=fold(s.remaining,empty<Job>,fun(acc,j:Job){if allDone(j.needs,s.done){append(acc,j)} else {acc}});
 let nextKeys=keys(ready);
 let rest=fold(s.remaining,empty<Job>,fun(acc,j:Job){if contains(nextKeys,j.key){acc} else {append(acc,j)}});
 let done=fold(nextKeys,s.done,fun(acc,k){append(acc,k)});
 if len(ready)==0 {s} else {#{done:done,waves:append(s.waves,ready),remaining:rest}}
}
fn topo(jobs:[Job]){
 let initial=#{done:empty<Text>,waves:empty<[Job]>,remaining:jobs};
 let final=fold(jobs,initial,waveStep);
 if len(final.remaining)>0 {raise Graph.Cycle(keys(final.remaining))} else {final.waves}
}
fn choose(j:Job,done:[Text]){
 if !allDone(j.needs,done){raise Job.Blocked(j.key)} else {
  if j.hold {raise Job.Held(j.key)} else {
   if j.current==j.target {raise Job.Current(j.key)} else {
    if j.target==99 {raise Job.Stop(j.key)} else {"change"}
   }
  }
 }
}
`;
const scopeS=`
fn scoped(f,j:Job,done:[Text],policy:Bool){
 let start=note("visit:"+j.key);
 if policy {
  ensure {f(j,done)} on Job.Held {note("held:"+j.key)} always {note("end:"+j.key)}
 } else {
  ensure {f(j,done)} on Job.Stop {note("halt:"+j.key)} always {note("end:"+j.key)}
 }
}
`;
const scopeH=`
fn scoped(f,j:Job,done:[Text],policy:Bool){
 let start=note("visit:"+j.key);
 if policy {
  ensure {handle {f(j,done)} with {Job.Held(k)=>{let cleanup=note("held:"+j.key);raise Job.Held(k)};}} always {note("end:"+j.key)}
 } else {
  ensure {handle {f(j,done)} with {Job.Stop(k)=>{let cleanup=note("halt:"+j.key);raise Job.Stop(k)};}} always {note("end:"+j.key)}
 }
}
`;
const rest=`
fn status(f,j:Job,done:[Text],policy:Bool){
 handle {scoped(f,j,done,policy)} with {
  Job.Blocked(k)=>{"blocked"}; Job.Held(k)=>{"held"}; Job.Current(k)=>{"current"};
 }
}
fn reconcileNode(f,s:State,j:Job,policy:Bool){
 let result=status(f,j,s.done,policy);
 let done=if result=="current" || result=="change" {append(s.done,j.key)} else {s.done};
 #{done:done,decisions:append(s.decisions,#{key:j.key,status:result,wave:s.wave}),wave:s.wave}
}
fn reconcileWave(f,s:State,wave:[Job],policy:Bool){
 let next=fold(wave,s,fun(acc:State,j:Job){reconcileNode(f,acc,j,policy)});
 #{done:next.done,decisions:next.decisions,wave:next.wave+1}
}
fn planner(f,jobs:[Job],policy:Bool){
 let valid=validate(jobs);
 let waves=topo(jobs);
 let final=fold(waves,#{done:empty<Text>,decisions:empty<Decision>,wave:0},fun(s:State,w:[Job]){reconcileWave(f,s,w,policy)});
 final.decisions
}
`;
const v2decl=declarations.replace(/^(outcome Graph\.[A-Za-z]+) /gm,"$1 fail ").replace(/^(outcome Job\.(Blocked|Held|Current)) /gm,"$1 alt ").replace("outcome Job.Stop ","outcome Job.Stop cancel ");
export const programs={S:types+declarations+common+scopeS+rest,H:types+declarations+common+scopeH+rest,V2:types+v2decl+common+scopeH+rest};
// Caller-defined ordinary classification report. Explicitly consumes labels;
// all successful decision records are preserved, error reports have no partial results.
export const report=`
fn report(f,jobs:[Job],policy:Bool){
 handle {
  let decisions=planner(f,jobs,policy);
  #{kind:"ok",label:"",payload:empty<Text>,classification:"",decisions:decisions}
 } with {
  Graph.Duplicate(k)=>{#{kind:"transfer",label:"Graph.Duplicate",payload:[k],classification:"fail",decisions:empty<Decision>}};
  Graph.Negative(k)=>{#{kind:"transfer",label:"Graph.Negative",payload:[k],classification:"fail",decisions:empty<Decision>}};
  Graph.Self(k)=>{#{kind:"transfer",label:"Graph.Self",payload:[k],classification:"fail",decisions:empty<Decision>}};
  Graph.Missing(k)=>{#{kind:"transfer",label:"Graph.Missing",payload:[k],classification:"fail",decisions:empty<Decision>}};
  Graph.DuplicateDep(k)=>{#{kind:"transfer",label:"Graph.DuplicateDep",payload:[k],classification:"fail",decisions:empty<Decision>}};
  Graph.Cycle(ks)=>{#{kind:"transfer",label:"Graph.Cycle",payload:ks,classification:"fail",decisions:empty<Decision>}};
  Job.Stop(k)=>{#{kind:"transfer",label:"Job.Stop",payload:[k],classification:"cancel",decisions:empty<Decision>}};
 }
}
`;
export const sizes={types,common,rest,scopeS,scopeH,declarations,v2decl};
const literal=x=>typeof x==="string"?JSON.stringify(x):typeof x==="number"||typeof x==="boolean"?String(x):
 Array.isArray(x)?(x.length?"["+x.map(literal).join(",")+"]":"empty<Text>"):
 "#{"+Object.entries(x).map(([k,v])=>k+":"+literal(v)).join(",")+"}";
export function input(fixture,withReport=false){
 const jobs=fixture.jobs.length?literal(fixture.jobs):"empty<Job>";
 return "fn main(){"+(withReport?"report":"planner")+"(choose,"+jobs+","+fixture.policy+")}";
}
