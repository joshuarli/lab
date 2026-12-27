// LAB67 restricted translation validator and independent bounded operational witness.
// This is an experiment DSL, never production XSH IR or an authenticated proof.
const seq=(...ops)=>({seq:ops.flat()});
const repeat=(order,body)=>({each:order,body});
const atom=(op,...args)=>({op,args});
const branded=(o)=>JSON.stringify(o);
const equal=(a,b)=>branded(a)===branded(b);
// Ordered product algebra. Sets alone are an over-approximation, never a move grant.
const semantic={
  poll:["interrupt"], pred:["read","fault","observe"], consume:["write","fault","observe"],
  enter:["owner"], acquire:["owner","fault"], register:["defer"], cleanup:["defer","read","observe"], release:["owner"], publish:["write","observe"],
  "private-alloc":["private","fault"], "private-list-append":["private"], "private-flag-update":["private"], "private-drop":["private"],
  "record-copy":["private","fault"], "record-reuse":["owner","write"], "update-record":["write","fault"], "retained-read":["read","observe"]
};
function summarize(node){
  if(node.seq) return {seq:node.seq.map(summarize)};
  if(node.each) return {each:node.each,body:summarize(node.body)};
  if(!semantic[node.op])throw Error("unknown operation "+node.op);
  return {op:node.op,args:node.args,facets:semantic[node.op]};
}
function predicateBody(plan){
  return seq(plan.poll!==false?[atom("poll","item")]:[],atom("enter","predicate"),atom("acquire","h"),atom("register","read h"),atom("pred","p","checked-first"),
    plan.cleanup!==false?[atom("cleanup","read h")]:[],atom("release","h"),
    atom(plan.strategy==="list"?"private-list-append":"private-flag-update","selected"));
}
function symbolic(kind,plan){
  if(kind==="sink"){
    if(!["list","flag","short"].includes(plan.strategy))throw Error("unknown sink strategy");
    return seq(atom("enter","outer"),atom("register","outer"),atom("poll","start"),
      plan.strategy==="list"?[atom("private-alloc","temp")]:[],
      plan.early?[atom("publish","premature")]:[],
      repeat(plan.strategy==="short"?"prefix":"all",predicateBody(plan)),
      atom("poll","end"),plan.strategy==="list"?[atom("private-drop","temp")]:[],
      atom("publish","nonempty"),atom("cleanup","outer"));
  }
  if(kind==="stage"){
    if(!["staged","mixed"].includes(plan.strategy))throw Error("unknown stage strategy");
    const p=seq(atom("poll","producer-item"),atom("pred","produce","checked-first"));
    const c=seq(atom("poll","consumer-item"),atom("consume","consume","checked-first"));
    return seq(atom("enter","outer"),atom("register","outer"),
      plan.strategy==="staged"?[repeat("all",p),repeat("all",c)]:[repeat("all",seq(...p.seq,...c.seq))],atom("publish","count"),atom("cleanup","outer"));
  }
  if(kind==="record"){
    if(!["copy","reuse"].includes(plan.strategy))throw Error("unknown record strategy");
    return seq(atom("enter","region"),atom("register","defer"),atom("poll","before-update"),
      atom(plan.strategy==="copy"?"record-copy":"record-reuse","binding","v0","v1"),
      atom("update-record","field","checked-add"),
      plan.earlyRelease?[atom("release","logical-owner")]:[],
      atom("retained-read","if-observable"),
      atom("poll","before-publish"),atom("publish","updated"),atom("cleanup","defer"),
      plan.earlyRelease?[]:[atom("release","logical-owner")]);
  }
  throw Error("unknown transformation");
}
function canonical(kind,node,facts){
  if(node.seq)return seq(...node.seq.map(n=>canonical(kind,n,facts)).filter(Boolean));
  if(node.each)return repeat(node.each,canonical(kind,node.body,facts));
  if(!semantic[node.op]) throw Error("unknown operation");
  // Only exact closed sink recurrence may erase private construction; the
  // predicate is a prior, still unconditional operation. No general DCE.
  if(kind==="sink"&&facts.exactTypedItems&&facts.sameCallback&&facts.sameSourceVersion&&facts.tempUnique&&facts.noIdentity&&facts.allocationTotal){
    if(["private-alloc","private-drop"].includes(node.op))return null;
    if(["private-list-append","private-flag-update"].includes(node.op))return atom("witness","nonempty-or-selected");
  }
  if(kind==="record"&&facts.exactRecordType&&facts.sameOwner&&facts.oneOwner&&facts.lastUse&&facts.noAlias&&facts.noDeferCapture&&facts.noIdentity&&facts.allocationTotal){
    if(["record-copy","record-reuse"].includes(node.op))return atom("witness","private-logical-update","v0","v1");
  }
  return node;
}
// Source and candidate effect schedules reconstructed by closed opcode
// semantics, not caller-provided effect tags. Evidence facts are premises
// of this model, NOT authenticated compiler facts.
const planShapes={sink:{strategies:["list","flag","short"],booleans:["poll","cleanup","early"]},stage:{strategies:["staged","mixed"],booleans:[]},record:{strategies:["copy","reuse"],booleans:["earlyRelease"]}};
const factShapes={sink:["exactTypedItems","sameCallback","sameSourceVersion","tempUnique","noIdentity","allocationTotal"],stage:[],record:["exactRecordType","sameOwner","oneOwner","lastUse","noAlias","noDeferCapture","noIdentity","allocationTotal"]};
function plain(o){return o!==null&&typeof o==="object"&&!Array.isArray(o)&&Object.getPrototypeOf(o)===Object.prototype;}
function malformed(kind,before,after,facts){
  if(!Object.hasOwn(planShapes,kind)||!plain(before)||!plain(after)||!plain(facts))return "unknown kind or nonrecord";
  const shape=planShapes[kind];
  for(const p of [before,after]){
    if(!shape.strategies.includes(p.strategy))return "unknown strategy";
    for(const k of Object.keys(p))if(k!=="strategy"&&(!shape.booleans.includes(k)||typeof p[k]!=="boolean"))return "unknown or mistyped plan field";
  }
  for(const k of Object.keys(facts))if(!factShapes[kind].includes(k)||typeof facts[k]!=="boolean")return "unknown or mistyped premise";
  return null;
}
function validate(kind,before,after,facts){
  const invalid=malformed(kind,before,after,facts);
  if(invalid)return {admitted:false,reason:invalid};
  summarize(symbolic(kind,before)); summarize(symbolic(kind,after));
  const a=canonical(kind,symbolic(kind,before),facts),b=canonical(kind,symbolic(kind,after),facts);
  return {admitted:equal(a,b),before:a,after:b};
}
const err=(kind,where)=>({kind,where});
function operational(kind,plan,env){
  const trace=[],owners=new Set();let terminal=null,value=null;
  const event=(name,...xs)=>trace.push([name,...xs]);
  const poll=(id)=>{event("poll",id);if(env.cancel===id)throw err("cancel",id)};
  const fail=(id)=>{if(env.fault===id)throw err("checked",id)};
  const withOuter=(body)=>{event("enter","outer");try{return body();}finally{event("cleanup","outer");}};
  function pred(i,x){
    const h="h:"+i;event("enter","predicate",i);owners.add(h);event("acquire",h);
    try{event("pred",i,x);fail("p:"+i);return x===1;}
    finally{if(plan.cleanup!==false)event("cleanup",h,x);owners.delete(h);event("release",h);}
  }
  try{
    if(kind==="sink") value=withOuter(()=>{
      poll("start");let a=[],flag=false;
      if(plan.strategy==="list"&&env.allocFail)throw err("allocation","temp");
      if(plan.early)event("publish","premature",false);
      for(let i=0;i<env.items.length;i++){
        if(plan.poll!==false)poll("item:"+i);
        const yes=pred(i,env.items[i]);
        if(plan.strategy==="list"){if(yes)a.push(env.items[i]);}
        else {if(yes)flag=true;}
        if(plan.strategy==="short"&&flag)break;
      }
      poll("end");
      if(env.retainedTemp&&plan.strategy==="list")event("retained-list",a.slice());
      const out=plan.strategy==="list"?a.length!==0:flag;
      event("publish",out);return out;
    });
    else if(kind==="stage")value=withOuter(()=>{
      let a=[],n=0;
      function produce(i){poll("producer:"+i);event("produce",i,env.items[i]);fail("p:"+i);return env.items[i]+1;}
      function consume(i,x){poll("consumer:"+i);event("consume",i,x);fail("c:"+i);n++;}
      if(plan.strategy==="staged"){for(let i=0;i<env.items.length;i++)a.push(produce(i));for(let i=0;i<a.length;i++)consume(i,a[i]);}
      else for(let i=0;i<env.items.length;i++)consume(i,produce(i));
      event("publish",n);return n;
    });
    else if(kind==="record"){
      event("enter","region");owners.add("logical-owner");const old={v:env.n}, retained=old;let updated=null, released=false;
      const release=()=>{owners.delete("logical-owner");event("release","logical-owner");released=true;};
      try{
        poll("before-update");
        if(plan.strategy==="copy"&&env.allocFail)throw err("allocation","record-copy");
        fail("add");updated=plan.strategy==="copy"?{v:old.v}:old;updated.v++;
        if(plan.earlyRelease)release();
        if(env.alias)event("retained-read",retained.v);
        if(env.identity)event("observed-storage",updated===old?"old":"new");
        poll("before-publish");event("publish",updated.v);value=updated.v;
      } finally {
        if(env.deferRead)event("cleanup-read",released?"released":retained.v);else event("cleanup","region");
        if(!released)release();
      }
    }else throw Error("bad model");
    terminal={kind:"ok"};
  }catch(e){terminal=e;}
  return {terminal,value,trace,owners:[...owners]};
}
const sinkGood={exactTypedItems:true,sameCallback:true,sameSourceVersion:true,tempUnique:true,noIdentity:true,allocationTotal:true};
const recGood={exactRecordType:true,sameOwner:true,oneOwner:true,lastUse:true,noAlias:true,noDeferCapture:true,noIdentity:true,allocationTotal:true};
const defs=[
  ["sink-all","sink",{strategy:"list"},{strategy:"flag"},sinkGood,true,{}],
  ["sink-short","sink",{strategy:"list"},{strategy:"short"},sinkGood,false,{}],
  ["drop-poll","sink",{strategy:"list"},{strategy:"flag",poll:false},sinkGood,false,{}],
  ["publish-early","sink",{strategy:"list"},{strategy:"flag",early:true},sinkGood,false,{}],
  ["drop-cleanup","sink",{strategy:"list"},{strategy:"flag",cleanup:false},sinkGood,false,{}],
  ["allocation-unproved","sink",{strategy:"list"},{strategy:"flag"},{...sinkGood,allocationTotal:false},false,{allocFail:true}],
  ["temp-escaped","sink",{strategy:"list"},{strategy:"flag"},{...sinkGood,tempUnique:false},false,{retainedTemp:true}],
  ["stage-self","stage",{strategy:"staged"},{strategy:"staged"},{},true,{}],
  ["stage-interleave","stage",{strategy:"staged"},{strategy:"mixed"},{},false,{}],
  ["unique-record","record",{strategy:"copy"},{strategy:"reuse"},recGood,true,{}],
  ["record-alias","record",{strategy:"copy"},{strategy:"reuse"},{...recGood,oneOwner:false,noAlias:false},false,{alias:true}],
  ["record-defer","record",{strategy:"copy"},{strategy:"reuse"},{...recGood,noDeferCapture:false,lastUse:false},false,{deferRead:true}],
  ["record-identity","record",{strategy:"copy"},{strategy:"reuse"},{...recGood,noIdentity:false},false,{identity:true}],
  ["record-alloc","record",{strategy:"copy"},{strategy:"reuse"},{...recGood,allocationTotal:false},false,{allocFail:true}],
  ["record-early-release","record",{strategy:"copy"},{strategy:"reuse",earlyRelease:true},recGood,false,{}],
];
const arrays=[[]];for(let n=1;n<=3;n++)for(let k=0;k<1<<n;k++)arrays.push(Array.from({length:n},(_,i)=>(k>>i)&1));
const rows=[];
for(const [id,kind,old,neo,facts,expect,extra] of defs){
  const v=validate(kind,old,neo,facts);let count=0,diff=0,witness=null;
  const cases=kind==="record"?[0,1,42].flatMap(n=>[null,"add"].flatMap(fault=>[null,"before-update","before-publish"].map(cancel=>({n,fault,cancel,...extra})))):arrays.flatMap(items=>{
    const faults=kind==="sink"?[null,...items.map((_,i)=>"p:"+i)]:[null,...items.flatMap((_,i)=>["p:"+i,"c:"+i])];
    const cancels=kind==="sink"?[null,"start","end",...items.map((_,i)=>"item:"+i)]:[null,...items.flatMap((_,i)=>["producer:"+i,"consumer:"+i])];
    return faults.flatMap(fault=>cancels.map(cancel=>({items,fault,cancel,...extra})));
  });
  for(const env of cases){count++;const a=operational(kind,old,env),b=operational(kind,neo,env);if(!equal(a,b)){diff++;witness??={env,reference:a,candidate:b};}}
  if(v.admitted!==expect||expect&&diff||!expect&&!diff)throw Error("gate disagreement: "+id+" "+JSON.stringify({v,count,diff,witness}));
  rows.push({id,admitted:v.admitted,cases:count,divergences:diff,firstWitness:witness});
}
// Independent malformed-certificate controls prevent accidental truthiness,
// unknown extension and unknown operation admission.
const validOld={strategy:"list"},validNew={strategy:"flag"};
const malformedCases=[
 ["unknown-plan-field","sink",validOld,{...validNew,hostEffect:true},sinkGood],
 ["mistyped-plan-field","sink",validOld,{...validNew,poll:"false"},sinkGood],
 ["unknown-strategy","sink",validOld,{strategy:"unknown"},sinkGood],
 ["mistyped-premise","sink",validOld,validNew,{...sinkGood,allocationTotal:"yes"}],
 ["unknown-premise","sink",validOld,validNew,{...sinkGood,undocumented:true}],
 ["missing-premise","sink",validOld,validNew,Object.fromEntries(Object.entries(sinkGood).filter(([k])=>k!=="allocationTotal"))],
 ["unknown-kind","unknown",validOld,validNew,sinkGood]
];
const schemaControls=malformedCases.map(([id,...args])=>({id,...validate(...args)}));
if(schemaControls.some(x=>x.admitted))throw Error("malformed or missing premise admitted");
// Set join is a conservative lattice projection only; ordered schedules
// remain distinct even when their unordered effect join is equal.
function joinedFacets(node){
 if(node.seq)return [...new Set(node.seq.flatMap(joinedFacets))].sort();
 if(node.each)return joinedFacets(node.body);
 if(!semantic[node.op])throw Error("unknown opcode");
 return [...semantic[node.op]].sort();
}
const ab=seq(atom("pred","p","checked-first"),atom("consume","c","checked-first"));
const ba=seq(atom("consume","c","checked-first"),atom("pred","p","checked-first"));
const effectJoinControl={sameUnordered:equal(joinedFacets(ab),joinedFacets(ba)),differentOrdered:!equal(summarize(ab),summarize(ba)),facets:joinedFacets(ab)};
if(!effectJoinControl.sameUnordered||!effectJoinControl.differentOrdered)throw Error("effect-lattice control failed");
console.log(JSON.stringify({rows,schemaControls,effectJoinControl,totals:{cases:rows.reduce((a,r)=>a+r.cases,0),admitted:rows.filter(r=>r.admitted).length,refused:rows.filter(r=>!r.admitted).length,divergences:rows.reduce((a,r)=>a+r.divergences,0)}},null,2));
