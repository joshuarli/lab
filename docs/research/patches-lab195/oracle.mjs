// Direct finite workflow oracle. Does not import either evaluator or authored program.
// The normal prefix is cut at a supplied pulse; each reached region gets exactly
// its formulaic reverse suffix. A pulse during that suffix is recorded but does
// not alter the already selected policy or remove any suffix element.
export function expected(c){
  const trace=[],captures=[];
  let first=null;
  function checkpoint(s){
    if(c.pulses.indexOf(s)!==-1){
      trace.push('cancel:'+s);
      if(first===null) first=s;
    }
    return first!==null;
  }
  const cancelled=()=>({kind:'cancel',site:first});
  const raw=c.kind===0?{kind:'success',value:c.payload}:{kind:'outcome',label:['','Event.Current','Event.Retry','Event.Fault'][c.kind],payload:c.payload};
  // Only a finite explicit acquisition prefix; no data from implementations.
  function acquired(id){
    if(checkpoint(id+'.before.acquire1'))return 0;
    trace.push('acquire:'+id+':1');
    if(checkpoint(id+'.after.acquire1'))return 1;
    trace.push('acquire:'+id+':2'); checkpoint(id+'.after.acquire2');return 2;
  }
  // Formula independent of the private ledger: suffix length is reached prefix length.
  function suffix(id,count,policy,reason){
    checkpoint(id+'.before.close');
    const why=first!==null?'cancel':reason.kind==='outcome'?reason.label:'ok';
    const revert=({'ok':false,'cancel':(policy===2||policy===3),'Event.Current':false,'Event.Retry':(policy===1||policy===3),'Event.Fault':true})[why];
    let n=count;
    while(n>0){
      if(revert)trace.push('revert:'+id+':'+n);
      trace.push('close:'+id+':'+n);
      checkpoint(id+'.during.close'+n);n--;
    }
    checkpoint(id+'.after.close');
    return first!==null?cancelled():reason;
  }
  const outerN=acquired('outer');
  let terminal=raw;
  if(first===null&&!checkpoint('outer.before.child')){
    const childN=acquired('child');
    if(first===null&&!checkpoint('child.before.body')){
      trace.push('body:child');checkpoint('child.after.body');
    }
    terminal=suffix('child',childN,c.child,raw);
    checkpoint('outer.after.child');
    if(first===null){
      if(c.mode!==0){
        trace.push('capture:child');captures.push(raw);checkpoint('outer.after.capture');
        if(first===null){
          if(c.mode===1){terminal={kind:'success',value:999};}
          else if(!checkpoint('outer.before.replay1')){
            trace.push('replay:1');
            if(c.mode===3){
              trace.push('observe:1');
              if(!checkpoint('outer.after.replay1')&&!checkpoint('outer.before.replay2'))trace.push('replay:2');
            }
          }
        }
      }
      if(first===null)checkpoint('outer.after.result');
    }
  }
  return {result:suffix('outer',outerN,c.outer,first!==null?cancelled():terminal),trace,captures,row:c.mode===1?[]:['Event.Current','Event.Fault','Event.Retry']};
}
