// Unchanged exact V6 checked for the no-cancel cohort, not extended with cancellation.
import {run} from './v6/inferred.mjs';
const def=`outcome Event.Current Int;
outcome Event.Retry Int;
outcome Event.Fault Int;
fn leaf(kind:Int,payload:Int)->Int {
 let event=note("body:child");
 if kind == 0 {payload} else {if kind==1 {raise Event.Current(payload)} else {if kind==2 {raise Event.Retry(payload)} else {raise Event.Fault(payload)}}}
}
`;
function owner(name,policy,body,canRaise=true){
  function one(n,inside){
    const on=canRaise?' on '+(policy&1?'Event.Fault, Event.Retry':'Event.Fault')+` {note("revert:${name}:${n}")}`:'';
    return `{let acquired${name}${n}=note("acquire:${name}:${n}"); ensure ${inside}${on} always {note("close:${name}:${n}")}}`;
  }
  return one(1,one(2,body));
}
export function buildSource(c){
  const child=owner('child',c.child,`{leaf(${c.kind},${c.payload})}`);
  let body=child;
  if(c.mode!==0){
    let tail='999';
    if(c.mode===2)tail='let r=note("replay:1"); resume(saved)';
    if(c.mode===3)tail=`let r=note("replay:1"); let consumed=handle {resume(saved)} with {Event.Current(v)=>{v}; Event.Retry(v)=>{v}; Event.Fault(v)=>{v};}; let seen=note("observe:1"); let r2=note("replay:2"); resume(saved)`;
    body=`{let saved=capture(fun()${child}); let c=note("capture:child"); ${tail}}`;
  }
  return def+'fn main()->Int '+owner('outer',c.outer,body,c.mode!==1)+'\n';
}
export function v6Ordinary(c){
  if(c.pulses.length)throw Error('actual V6 has no external cancellation domain');
  return run(buildSource(c));
}
