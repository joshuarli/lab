// Same fictional workflow authored as a region graph for the obligation ledger.
export function programB(c){
  return {
    outer:{owner:'outer',policy:c.outer,obligations:[1,2]},
    child:{owner:'child',policy:c.child,obligations:[1,2]},
    continuation:['direct','store-only','replay','observe-then-replay'][c.mode],
    value:c.payload,label:['','Event.Current','Event.Retry','Event.Fault'][c.kind]
  };
}
