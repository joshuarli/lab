// Frozen finite exposed fixture domain. No host resources, I/O or timers.
export const sites = [
  'outer.before.acquire1','outer.after.acquire1','outer.after.acquire2','outer.before.child',
  'child.before.acquire1','child.after.acquire1','child.after.acquire2','child.before.body','child.after.body',
  'child.before.close','child.during.close2','child.during.close1','child.after.close',
  'outer.after.child','outer.after.capture','outer.before.replay1','outer.after.replay1','outer.before.replay2',
  'outer.after.result','outer.before.close','outer.during.close2','outer.during.close1','outer.after.close'
];
export const doublePulses = [
  ['child.before.acquire1','outer.during.close1'],
  ['child.after.acquire1','child.during.close1'],
  ['child.before.close','outer.during.close2'],
  ['child.during.close2','child.during.close1'],
  ['child.during.close1','outer.during.close2'],
  ['outer.after.capture','outer.during.close1'],
  ['outer.during.close2','outer.during.close1'],
  ['outer.during.close1','outer.after.close']
];
export function baseCases(){
  const out=[];
  for(let outer=0;outer<4;outer++)for(let child=0;child<4;child++)
  for(let kind=0;kind<4;kind++)for(let mode=0;mode<4;mode++) {
    out.push({id:`${outer}-${child}-${kind}-${mode}`, outer,child,kind,mode,payload:kind*101+outer*10+child-30});
  }
  return out;
}
export function fixtures(){
  return baseCases().flatMap(c=>[[],...sites.map(s=>[s]),...doublePulses].map((pulses,i)=>({...c,id:c.id+':'+i,pulses})));
}
