// Lexically nested cleanup reference arm, extending V6 only within this pure finite model.
export function structural(c, authored){
  const trace=[],captures=[];
  let cancellation;
  function gate(site){
    if(c.pulses.includes(site)){
      trace.push('cancel:'+site);
      cancellation ??= {kind:'cancel',site};
    }
    return cancellation;
  }
  function scope(name,policy,body){
    const owned=[];
    let terminal;
    if(!(terminal=gate(name+'.before.acquire1'))){
      for(const n of [1,2]){
        owned.push(n);trace.push(`acquire:${name}:${n}`);
        if((terminal=gate(name+'.after.acquire'+n)))break;
      }
    }
    if(!terminal)terminal=body();
    if(gate(name+'.before.close'))terminal=cancellation;
    const reason=terminal;
    for(const n of owned.reverse()){
      const revert=reason.kind==='cancel' ? (policy&2)!==0 : reason.kind==='outcome'&&(reason.label==='Event.Fault'||reason.label==='Event.Retry'&&(policy&1)!==0);
      if(revert)trace.push(`revert:${name}:${n}`);
      trace.push(`close:${name}:${n}`);
      gate(name+'.during.close'+n);
    }
    gate(name+'.after.close');
    return cancellation??terminal;
  }
  function leaf(){
    if(gate('child.before.body'))return cancellation;
    trace.push('body:child');
    const result=c.kind===0?{kind:'success',value:c.payload}:{kind:'outcome',label:['','Event.Current','Event.Retry','Event.Fault'][c.kind],payload:c.payload};
    return gate('child.after.body')??result;
  }
  function capture(result){
    if(result.kind==='cancel')return result;
    trace.push('capture:child');captures.push(result);
    return gate('outer.after.capture')??{kind:'stored',saved:result};
  }
  function replay(saved,index){
    if(gate('outer.before.replay'+index))return cancellation;
    trace.push('replay:'+index);
    return saved;
  }
  const result=authored({scope,gate,leaf,capture,replay,trace,finish:terminal=>gate('outer.after.result')??terminal},c);
  return {result,trace,captures,row:c.mode===1?[]:['Event.Current','Event.Fault','Event.Retry']};
}
