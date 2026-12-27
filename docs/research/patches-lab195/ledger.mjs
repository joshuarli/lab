// Finite explicit region transition machine: ordinary data does not own obligations.
// The ledger is private, one-shot, and scoped by a stable region identity.
export function ledger(c,program){
  const trace=[],captures=[],frames=[],owned=new Map();
  let pending, final, saved;
  const record=(...parts)=>trace.push(parts.join(':'));
  const pulse=site=>{
    if(c.pulses.includes(site)){
      record('cancel',site);
      if(!pending)pending={kind:'cancel',site};
    }
    return pending;
  };
  const enter=spec=>{
    if(frames.some(f=>f.spec.owner===spec.owner))throw Error('duplicate active owner');
    const f={spec,phase:'enter',index:0,reason:null}; frames.push(f);
  };
  const leave=(f,reason)=>{f.reason=reason;f.phase='begin-close';};
  const finish=(f,reason)=>{
    if(reason.kind!=='cancel') pulse(f.spec.owner+'.after.result');
    leave(f,pending??reason);
  };
  const shouldRevert=(policy,reason)=>{
    if(reason.kind==='cancel')return Boolean(policy&2);
    return reason.kind==='outcome'&&(reason.label==='Event.Fault'||reason.label==='Event.Retry'&&Boolean(policy&1));
  };
  enter(program.outer);
  while(frames.length){
    const f=frames.at(-1), name=f.spec.owner;
    switch(f.phase){
      case 'enter': {
        if(pulse(name+'.before.acquire1'))leave(f,pending);
        else f.phase='acquire';
        break;
      }
      case 'acquire': {
        const n=f.spec.obligations[f.index++],id=name+':'+n;
        if(owned.has(id))throw Error('duplicate obligation');
        owned.set(id,{name,n});record('acquire',name,n);
        if(pulse(name+'.after.acquire'+n))leave(f,pending);
        else if(f.index===f.spec.obligations.length)f.phase='body';
        break;
      }
      case 'body': {
        if(name==='outer'){
          if(pulse('outer.before.child'))leave(f,pending);
          else{f.phase='child-return';enter(program.child);}
        }else{
          if(pulse('child.before.body'))leave(f,pending);
          else{
            record('body','child');
            const terminal=program.label?{kind:'outcome',label:program.label,payload:program.value}:{kind:'success',value:program.value};
            leave(f,pulse('child.after.body')??terminal);
          }
        }
        break;
      }
      case 'child-return': {
        if(pulse('outer.after.child')){leave(f,pending);break;}
        if(program.continuation==='direct'){finish(f,f.childResult);break;}
        if(f.childResult.kind==='cancel'){
          // Cancellation cannot acquire a stored ordinary value.
          leave(f,f.childResult); break;
        }
        saved=f.childResult;record('capture','child');captures.push(saved);
        if(pulse('outer.after.capture')){leave(f,pending);break;}
        if(program.continuation==='store-only'){finish(f,{kind:'success',value:999});break;}
        f.phase='replay1';break;
      }
      case 'replay1': {
        if(pulse('outer.before.replay1')){leave(f,pending);break;}
        record('replay',1);
        if(program.continuation==='replay'){finish(f,saved);break;}
        record('observe',1);
        if(pulse('outer.after.replay1')){leave(f,pending);break;}
        f.phase='replay2';break;
      }
      case 'replay2': {
        if(pulse('outer.before.replay2')){leave(f,pending);break;}
        record('replay',2);finish(f,saved);break;
      }
      case 'begin-close': {
        f.reason=pulse(name+'.before.close')??f.reason;
        // Policy selection occurs once. Cancel during cleanup is deferred until this owner is closed.
        f.closeOrder=[...owned.entries()].filter(([,o])=>o.name===name).reverse();
        f.phase='close';break;
      }
      case 'close': {
        const next=f.closeOrder.shift();
        if(next){
          const [id,o]=next;
          if(!owned.delete(id))throw Error('obligation closed twice');
          const reason=f.reason;
          if(shouldRevert(f.spec.policy,reason))record('revert',name,o.n);
          record('close',name,o.n);
          pulse(name+'.during.close'+o.n);
        }else{
          pulse(name+'.after.close');
          const result=pending??f.reason;
          if([...owned.values()].some(o=>o.name===name))throw Error('owner exits with live obligation');
          frames.pop();if(frames.length)frames.at(-1).childResult=result;else final=result;
        }
        break;
      }
      default:throw Error('unknown phase');
    }
  }
  if(owned.size)throw Error('live obligation escaped');
  return {result:final,trace,captures,row:c.mode===1?[]:['Event.Current','Event.Fault','Event.Retry']};
}
