// LAB84 private byte image certificate prototype. Abstract immutable Bytes,
// exact i64 arithmetic, modeled logical effects, not XSH IR authentication.
const MAX=(1n<<63n)-1n;
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const inRange=(n,s,l)=>0n<=n&&n<=MAX&&0n<=s&&s<=n&&0n<=l&&l<=n-s;
const oracleRange=(n,s,l)=>n>=0n&&n<=MAX&&s>=0n&&s<=MAX&&l>=0n&&l<=MAX&&s+l<=n&&s+l<=MAX;
const facts={privateOwner:true,noEscape:true,noFeedback:true,noObserver:true,exactViews:true,allocationSchedule:true};
const keys=Object.keys(facts).sort();
const descKeys=["start","data","declared","source","version","kind"].sort();
const plain=x=>x!==null&&typeof x==="object"&&!Array.isArray(x)&&Object.getPrototypeOf(x)===Object.prototype;
const p=(start,data,id)=>({start,data,declared:data.length,source:id,version:id,kind:"external"});
function cert(n,patches,f){
 if(!plain(f)||Object.keys(f).sort().join(",")!==keys.join(",")||keys.some(k=>f[k]!==true))return {ok:false,reason:"ownership/identity/allocation premise"};
 if(!Number.isSafeInteger(n)||!inRange(BigInt(n),0n,0n))return {ok:false,reason:"size"};
 if(!Array.isArray(patches))return {ok:false,reason:"descriptor list"};
 for(const [i,x] of patches.entries()){
  if(!plain(x)||Object.keys(x).sort().join(",")!==descKeys.join(",")||!Number.isSafeInteger(x.start)||!Number.isSafeInteger(x.declared)||!Array.isArray(x.data)||x.data.some(y=>!Number.isInteger(y)||y<0||y>255)||x.kind!=="external"||typeof x.source!=="string"||x.source!==x.version||x.declared!==x.data.length)return {ok:false,reason:"exact immutable descriptor",i};
  if(!inRange(BigInt(n),BigInt(x.start),BigInt(x.declared)))return {ok:false,reason:"bounds",i};
 }
 // Stability/order of original operations lives in the separate schedule.
 // Empty regions still have evaluation/check events; they cover no bytes.
 const ordered=patches.filter(x=>x.declared>0).slice().sort((a,b)=>a.start-b.start);
 let cursor=0;const chunks=[];
 for(const r of ordered){
  if(r.start<cursor)return {ok:false,reason:"overlap"};
  chunks.push({zero:r.start-cursor},{data:r.data.slice()});cursor=r.start+r.declared;
 }
 chunks.push({zero:n-cursor});
 return {ok:true,chunks};
}
function materialize(c){
 return c.chunks.flatMap(x=>x.zero!==undefined?Array(x.zero).fill(0):x.data);
}
function reference(n,patches){
 const out=Array(n).fill(0);
 for(const [i,x] of patches.entries()){
  if(x.start<0||x.start+x.data.length>n)return {ok:false,first:i};
  for(let j=0;j<x.data.length;j++)out[x.start+j]=x.data[j];
 }
 return {ok:true,out};
}
function naiveSorted(n,patches){
 let at=0,out=[];
 for(const x of patches.filter(x=>x.data.length>0).slice().sort((a,b)=>a.start-b.start)){
  if(x.start<at)return {ok:false};out.push(...Array(x.start-at).fill(0),...x.data);at=x.start+x.data.length;
 }
 if(at>n)return {ok:false};out.push(...Array(n-at).fill(0));return {ok:true,out};
}
let ranges=0,rangeMismatch=0,wrapCounter=0,negativeCounter=0,emptyCounter=0;const first={};
for(const n of [0n,1n,7n,MAX-2n,MAX])for(const s of [-1n,0n,1n,6n,7n,MAX-1n,MAX])for(const l of [0n,1n,2n,7n,MAX]){
 ranges++;const a=inRange(n,s,l),b=oracleRange(n,s,l);if(a!==b)rangeMismatch++;
 const wrap=s>=0n&&l>=0n&&BigInt.asIntN(64,s+l)<=n;
 if(wrap&&!a){wrapCounter++;first.wrap??=[n,s,l].map(String);}
 if(s+l<=n&&l>=0n&&s<0n&&!a){negativeCounter++;first.negative??=[n,s,l].map(String);}
 if(a&&s===n&&l===0n){emptyCounter++;first.empty??=[n,s,l].map(String);}
}
let cases=0,accepted=0,invalid=0,overlap=0,divergent=0,overlapMutant=0,emptyAccepted=0,unsortedAccepted=0;
const example={};
for(let n=0;n<=6;n++){
 const ds=[];for(let s=-1;s<=n+1;s++)for(let l=0;l<=3;l++)ds.push([s,l]);
 const sets=[[],...ds.map(x=>[x]),...ds.flatMap(x=>ds.map(y=>[x,y]))];
 for(const s of sets){
  const patches=s.map(([start,len],i)=>p(start,Array(len).fill(i+1),"view:"+i));
  const r=reference(n,patches),c=cert(n,patches,facts);cases++;
  if(c.ok){
   accepted++;if(!r.ok||!eq(materialize(c),r.out))divergent++;
   if(patches.some(x=>x.data.length===0&&x.start===n))emptyAccepted++;
   if(patches.length===2&&patches[0].start>patches[1].start)unsortedAccepted++;
  }else if(!r.ok){invalid++;example.invalid??={n,patches,reference:r,proof:c};}
  else{overlap++;const bad=naiveSorted(n,patches);if(!eq(bad,r)){overlapMutant++;example.overlap??={n,patches,reference:r,candidate:bad};}}
 }
}
// Triple independent order permutation and touching intervals, incl terminal empty.
const triple=[p(4,[9],"c"),p(0,[1,2],"a"),p(2,[3,4],"b")];
let triples=0;
for(let i=0;i<3;i++)for(let j=0;j<3;j++)if(i!==j){let k=3-i-j;let ps=[triple[i],triple[j],triple[k],p(5,[],"end")],r=reference(5,ps),c=cert(5,ps,facts);triples++;if(!c.ok||!r.ok||!eq(materialize(c),r.out))throw Error("triple divergence");}
const good=[p(0,[7],"view-a")];
const badFacts=[...keys.map(k=>[k,{...facts,[k]:false}]),["truthy",{...facts,privateOwner:"yes"}],["unknown",{...facts,unknown:true}]];
const factRefusals=badFacts.map(([id,f])=>({id,...cert(4,good,f)}));
const descriptorRefusals=[
 ["stale-view",{...good[0],version:"other"}],
 ["wrong-length",{...good[0],declared:2}],
 ["feedback",{...good[0],kind:"builder-read"}],
 ["invalid-byte",{...good[0],data:[256]}],
 ["negative-length",{...good[0],declared:-1}]
].map(([id,x])=>({id,...cert(4,[x],facts)}));
if(rangeMismatch||!wrapCounter||!negativeCounter||!emptyCounter||!accepted||!invalid||!overlap||divergent||!overlapMutant||!emptyAccepted||!unsortedAccepted||factRefusals.some(x=>x.ok)||descriptorRefusals.some(x=>x.ok))throw Error("finite interval controls failed");
// Independent logical event oracle: source physically zeros and patches bytes;
// candidate retains order of original logical events and reifies sorted image
// only at publication, under already authenticated allocation premise.
const req=[p(4,[9],"late"),p(0,[1,2],"early"),p(5,[],"empty")];
function execute(strategy,inject){
 let trace=[],terminal=null,published=null,owned=new Set(),buf=[];
 const step=id=>{trace.push(id);if(inject===id)throw {error:id==="reserve"?"allocation":id.startsWith("prepare:")?"checked":"cancel",id}};
 const final=()=>{if(strategy==="early-publish"){trace.push("published-early");published=[...buf];}};
 try{
  if(strategy!=="late-reserve")step("reserve");
  for(let i=0;i<5;i++){if(strategy!=="skip-zero-poll")step("zero-poll:"+i);buf.push(0)}
  const ops=req.map((x,i)=>({x,i}));if(strategy==="sorted-eval")ops.sort((a,b)=>a.x.start-b.x.start);
  for(const {x,i} of ops){
   if(strategy==="skip-empty"&&x.data.length===0)continue;
   const owner="h:"+i;owned.add(owner);trace.push("acquire:"+i);
   try{step("prepare:"+i);}finally{if(strategy!=="drop-cleanup")trace.push("defer-read:"+i);owned.delete(owner);trace.push("release:"+i)}
   step("bounds:"+i);
   for(let j=0;j<x.data.length;j++){
    if(strategy!=="skip-write-poll")step("write-poll:"+i+":"+j);
    if(strategy==="reference")buf[x.start+j]=x.data[j];
   }
   final();
  }
  if(strategy==="late-reserve")step("reserve");
  step("publish-poll");
  published=strategy==="reference"?buf:materialize(cert(5,req,facts));
  trace.push("publish");
  terminal={ok:true};
 }catch(err){terminal=err}
 finally{trace.push("outer-defer")}
 return {trace,terminal,published,owned:[...owned]};
}
const normal=execute("reference",null);
// Inject only logical explicit check/poll/reservation IDs, not cleanup
// internals: cleanup failures and actual runtime mapping remain held.
const injections=[null,...normal.trace.filter(x=>x==="reserve"||x==="publish-poll"||x.startsWith("zero-poll:")||x.startsWith("prepare:")||x.startsWith("bounds:")||x.startsWith("write-poll:"))];
const schedules=[];
for(const strategy of ["candidate","late-reserve","skip-zero-poll","sorted-eval","skip-empty","drop-cleanup","skip-write-poll","early-publish"]){
 let diff=0,witness=null;
 for(const inject of injections){let a=execute("reference",inject),b=execute(strategy,inject);if(!eq(a,b)){diff++;witness??={inject,reference:a,candidate:b}}}
 if((strategy==="candidate"&&diff)||(strategy!=="candidate"&&!diff))throw Error("schedule unexpected "+strategy);
 schedules.push({strategy,cases:injections.length,divergences:diff,witness});
}
const schemaRefusals=[
 ["extra-descriptor",[{...good[0],externalEffect:"write"}],facts],
 ["missing-descriptor",[{start:0,data:[7],declared:1,source:"a",version:"a"}],facts],
 ["null-descriptor",[null],facts],
 ["nonlist-descriptors",null,facts],
 ["nonbytes-data",[{...good[0],data:"7"}],facts],
 ["noninteger-byte",[{...good[0],data:[1.5]}],facts],
 ["nonrecord-premise",good,[]]
].map(([id,ps,f])=>({id,...cert(4,ps,f)}));
if(schemaRefusals.some(x=>x.ok))throw Error("schema control admitted");
console.log(JSON.stringify({ranges,rangeMismatch,wrapCounter,negativeCounter,emptyCounter,first,cases,accepted,invalid,overlap,divergent,overlapMutant,emptyAccepted,unsortedAccepted,triples,example,factRefusals,descriptorRefusals,schedules,schemaRefusals},null,2));
