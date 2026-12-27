export const labels=["Route.Current","Route.Ahead","Route.Busy","Route.Empty","Fault.Invalid","Control.Stop"];
const all=labels.join(",");
const types=`
type Snap={id:Text,seen:Int,quota:Int,valid:Bool,stop:Bool};
type Request={key:Text,target:Int,strict:Bool,snapshots:[Snap]};
type Decision={key:Text,id:Text,seen:Int,target:Int};
outcome Route.Current {key:Text,id:Text,seen:Int,target:Int};
outcome Route.Ahead {key:Text,id:Text,seen:Int,target:Int};
outcome Route.Busy {key:Text,id:Text,quota:Int};
outcome Route.Empty {key:Text,target:Int};
outcome Fault.Invalid {key:Text,id:Text,seen:Int};
outcome Control.Stop {key:Text,id:Text};
type Saved=Captured[Decision,!{${all}}];
type State={held:Saved,pending:Bool,attempted:Bool};
`;
const commonBefore=`
fn probe(q:Request,s:Snap){
 let t=note("inspect:"+q.key+":"+s.id);
 if s.stop {raise Control.Stop(#{key:q.key,id:s.id})} else {
  if !s.valid || s.seen<0 {raise Fault.Invalid(#{key:q.key,id:s.id,seen:s.seen})} else {
   if s.seen==q.target {raise Route.Current(#{key:q.key,id:s.id,seen:s.seen,target:q.target})} else {
    if s.seen>q.target {raise Route.Ahead(#{key:q.key,id:s.id,seen:s.seen,target:q.target})} else {
     if s.quota<1 {raise Route.Busy(#{key:q.key,id:s.id,quota:s.quota})} else {
      let plan=note("plan:"+q.key+":"+s.id);
      #{key:q.key,id:s.id,seen:s.seen,target:q.target}
     }
    }
   }
  }
 }
}
`;
const innerA=`
fn attempt(q:Request,s:Snap){
 ensure {probe(q,s)} on Fault.Invalid, Control.Stop {note("attempt-revert:"+q.key+":"+s.id)} always {note("attempt-close:"+q.key+":"+s.id)}
}
`;
const scopeB=`
fn closeScope<r>(body:()->Decision !{r},close:(Saved)->Unit !{}){
 let saved=capture(body);
 let closed=close(saved);
 resume(saved)
}
fn attemptPolicy(saved:Saved,q:Request,s:Snap){
 let chosen=handle {let d=resume(saved);unit} with{
  Route.Current(p)=>{unit};Route.Ahead(p)=>{unit};Route.Busy(p)=>{unit};Route.Empty(p)=>{unit};
  Fault.Invalid(p)=>{note("attempt-revert:"+q.key+":"+s.id)};Control.Stop(p)=>{note("attempt-revert:"+q.key+":"+s.id)};
 };
 note("attempt-close:"+q.key+":"+s.id)
}
fn attempt(q:Request,s:Snap){
 closeScope(fun(){probe(q,s)},fun(saved:Saved){attemptPolicy(saved,q,s)})
}
`;
const retryCommon=`
fn busy(saved:Saved){
 handle {let d=resume(saved);false} with{
  Route.Current(p)=>{false};Route.Ahead(p)=>{false};Route.Busy(p)=>{true};Route.Empty(p)=>{false};
  Fault.Invalid(p)=>{false};Control.Stop(p)=>{false};
 }
}
fn attempts(q:Request){
 let start:State=#{held:capture(fun()->Decision{raise Route.Empty(#{key:q.key,target:q.target})}),pending:true,attempted:false};
 let final=fold(q.snapshots,start,fun(state:State,s:Snap){
  if state.pending{
   let again=if state.attempted {note("retry:"+q.key)} else {unit};
   let result=capture(fun(){attempt(q,s)});
   #{held:result,pending:busy(result),attempted:true}
  } else {state}
 });
 resume(final.held)
}
`.replace("let start:State=","let start=");
// Annotation of the initial Saved row is performed at one ordinary typed boundary.
const startHelper=`fn initState(c:Saved)->State{#{held:c,pending:true,attempted:false}}\n`;
const retry= startHelper+retryCommon.replace('let start=#{held:capture(fun()->Decision{raise Route.Empty(#{key:q.key,target:q.target})}),pending:true,attempted:false};','let start=initState(capture(fun()->Decision{raise Route.Empty(#{key:q.key,target:q.target})}));');
const outerA=`
fn reconcile(q:Request){
 if q.strict {
  ensure {attempts(q)} on Route.Busy, Fault.Invalid, Control.Stop {note("outer-revert:"+q.key)} always {note("outer-close:"+q.key)}
 } else {
  ensure {attempts(q)} on Fault.Invalid, Control.Stop {note("outer-revert:"+q.key)} always {note("outer-close:"+q.key)}
 }
}
`;
const outerB=`
fn outerPolicy(saved:Saved,q:Request){
 let chosen=handle {let d=resume(saved);unit} with{
  Route.Current(p)=>{unit};Route.Ahead(p)=>{unit};Route.Busy(p)=>{if q.strict {note("outer-revert:"+q.key)} else {unit}};
  Route.Empty(p)=>{unit};Fault.Invalid(p)=>{note("outer-revert:"+q.key)};Control.Stop(p)=>{note("outer-revert:"+q.key)};
 };
 note("outer-close:"+q.key)
}
fn reconcile(q:Request){closeScope(fun(){attempts(q)},fun(saved:Saved){outerPolicy(saved,q)})}
`;
const report=`
fn shown(status:Text,key:Text,id:Text,seen:Int,target:Int,quota:Int){#{status:status,key:key,id:id,seen:seen,target:target,quota:quota}}
fn classify(q:Request,saved:Saved){
 handle {let d=resume(saved);shown("change",d.key,d.id,d.seen,d.target,0)} with{
  Route.Current(p)=>{shown("current",p.key,p.id,p.seen,p.target,0)};
  Route.Ahead(p)=>{shown("ahead",p.key,p.id,p.seen,p.target,0)};
  Route.Busy(p)=>{shown(if q.strict {"busy-failure"} else {"busy-defer"},p.key,p.id,0,0,p.quota)};
  Route.Empty(p)=>{shown("empty",p.key,"",0,p.target,0)};
  Fault.Invalid(p)=>{shown("invalid",p.key,p.id,p.seen,0,0)};
  Control.Stop(p)=>{shown("stop",p.key,p.id,0,0,0)};
 }
}
fn result(q:Request){let c=capture(fun(){reconcile(q)});#{stored:c,report:classify(q,c)}}
`;
export const programs={A:types+commonBefore+innerA+retry+outerA+report,B:types+commonBefore+scopeB+retry+outerB+report};
export const sections={types,commonBefore,innerA,scopeB,retry,outerA,outerB,report};
const states=["change","current","ahead","busy","invalid","stop","stop-invalid"];
function snap(kind,target,id){
 const base={id,seen:target-1,quota:1,valid:true,stop:false};
 switch(kind){
  case "current":return {...base,seen:target};
  case "ahead":return {...base,seen:target+1};
  case "busy":return {...base,quota:0};
  case "invalid":return {...base,valid:false,seen:-1};
  case "stop":return {...base,stop:true};
  case "stop-invalid":return {...base,stop:true,valid:false,seen:-1,quota:0};
  default:return base;
 }
}
export const fixtures=[];
for(const target of [1,3])for(const strict of [false,true]){
 for(const first of states)for(const second of ["none",...states]){
  const key=target+"-"+(strict?"strict":"lenient")+"-"+first+"-"+second;
  fixtures.push({key,target,strict,snapshots:[snap(first,target,"a"),...(second==="none"?[]:[snap(second,target,"b")])]});
 }
 for(const last of states)fixtures.push({key:target+"-"+strict+"-triple-"+last,target,strict,snapshots:[snap("busy",target,"a"),snap("busy",target,"b"),snap(last,target,"c")]});
 fixtures.push({key:target+"-"+strict+"-empty",target,strict,snapshots:[]});
}
const lit=x=>typeof x==="string"?JSON.stringify(x):typeof x==="number"||typeof x==="boolean"?String(x):Array.isArray(x)?(x.length?"["+x.map(lit).join(",")+"]":"empty<Snap>"):"#{"+Object.entries(x).map(([k,v])=>k+":"+lit(v)).join(",")+"}";
export const main=q=>"fn main(){result("+lit(q)+")}";
