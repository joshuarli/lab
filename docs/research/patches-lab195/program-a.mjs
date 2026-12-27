// Program authored using lexical scope/capture/replay combinators.
export function programA(e,c){
  return e.scope('outer',c.outer,()=>{
    const stopped=e.gate('outer.before.child');if(stopped)return stopped;
    const result=e.scope('child',c.child,e.leaf);
    const pending=e.gate('outer.after.child');if(pending)return pending;
    if(c.mode===0)return e.finish(result);
    const stored=e.capture(result);if(stored.kind==='cancel')return stored;
    if(c.mode===1)return e.finish({kind:'success',value:999});
    const first=e.replay(stored.saved,1);if(first.kind==='cancel')return first;
    if(c.mode===2)return e.finish(first);
    e.trace.push('observe:1');
    const interrupted=e.gate('outer.after.replay1');if(interrupted)return interrupted;
    const second=e.replay(stored.saved,2);
    return second.kind==='cancel'?second:e.finish(second);
  });
}
