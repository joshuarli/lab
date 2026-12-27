// Pure fictional source fields; not an implementation of any system API.
const types=`
type Entry={key:Text,revision:Int,size:Int,digest:Text,readyAfter:Int};
type Request={key:Text,revision:Int,size:Int,digest:Text,attempt:Int,current:Int};
type Decision={key:Text,current:Int,target:Int};
outcome Catalog.Missing {key:Text};
outcome Catalog.Ambiguous {key:Text,count:Int};
outcome Read.Unavailable {key:Text,attempt:Int,readyAfter:Int};
outcome Read.Stale {key:Text,requested:Int,actual:Int};
outcome Verify.Size {key:Text,expected:Int,actual:Int};
outcome Verify.Digest {key:Text,expected:Text,actual:Text};
outcome Plan.Conflict {key:Text,current:Int,target:Int};
outcome Plan.Already {key:Text,revision:Int};
`;
const leaves=`
fn lookupEntry(catalog:[Entry],key:Text){
 let visited=note("lookup:"+key);
 let matches=fold(catalog,empty<Entry>,fun(out,e:Entry){if e.key==key {append(out,e)} else {out}});
 if len(matches)==0 {raise Catalog.Missing(#{key:key})} else {
  if len(matches)>1 {raise Catalog.Ambiguous(#{key:key,count:len(matches)})} else {
   fold(matches,#{key:"",revision:0,size:0,digest:"",readyAfter:0},fun(ignored,e){e})
  }
 }
}
fn observeEntry(e:Entry,q:Request){
 let visited=note("read:"+q.key);
 if q.attempt<e.readyAfter {raise Read.Unavailable(#{key:q.key,attempt:q.attempt,readyAfter:e.readyAfter})} else {
  if q.revision!=e.revision {raise Read.Stale(#{key:q.key,requested:q.revision,actual:e.revision})} else {e}
 }
}
fn verifyEntry(e:Entry,q:Request){
 let visited=note("verify:"+q.key);
 if q.size!=e.size {raise Verify.Size(#{key:q.key,expected:q.size,actual:e.size})} else {
  if q.digest!=e.digest {raise Verify.Digest(#{key:q.key,expected:q.digest,actual:e.digest})} else {e}
 }
}
fn compareEntry(e:Entry,q:Request){
 let visited=note("plan:"+q.key);
 if q.current>e.revision {raise Plan.Conflict(#{key:q.key,current:q.current,target:e.revision})} else {
  if q.current==e.revision {raise Plan.Already(#{key:q.key,revision:e.revision})} else {#{key:q.key,current:q.current,target:e.revision}}
 }
}
`;
export const labels=["Catalog.Missing","Catalog.Ambiguous","Read.Unavailable","Read.Stale","Verify.Size","Verify.Digest","Plan.Conflict","Plan.Already"];
const bound=labels.join(",");
const broadWrappers=`
fn broadenEntry(c:Captured[Entry,!{${bound}}]){resume(c)}
fn broadenDecision(c:Captured[Decision,!{${bound}}]){resume(c)}
fn lookupApi(catalog:[Entry],key:Text){broadenEntry(capture(fun(){lookupEntry(catalog,key)}))}
fn readApi(e:Entry,q:Request){broadenEntry(capture(fun(){observeEntry(e,q)}))}
fn verifyApi(e:Entry,q:Request){broadenEntry(capture(fun(){verifyEntry(e,q)}))}
fn planApi(e:Entry,q:Request){broadenDecision(capture(fun(){compareEntry(e,q)}))}
`;
const preciseWrappers=`
fn lookupApi(catalog:[Entry],key:Text){lookupEntry(catalog,key)}
fn readApi(e:Entry,q:Request){observeEntry(e,q)}
fn verifyApi(e:Entry,q:Request){verifyEntry(e,q)}
fn planApi(e:Entry,q:Request){compareEntry(e,q)}
`;
const composition=`
fn prepare(catalog:[Entry],q:Request){
 let e=lookupApi(catalog,q.key);
 let observed=readApi(e,q);
 verifyApi(observed,q)
}
fn pipeline(catalog:[Entry],q:Request){
 let verified=prepare(catalog,q);
 planApi(verified,q)
}
fn optionalLookup(catalog:[Entry],key:Text){
 handle {lookupApi(catalog,key)} with {Catalog.Missing(p)=>{#{key:p.key,revision:0,size:0,digest:"",readyAfter:0}};}
}
fn batch(f,catalog:[Entry],requests:[Request]){
 map(requests,fun(q:Request){capture(fun(){f(catalog,q)})})
}
fn replay(c){resume(c)}
fn replayAll(values){map(values,fun(c){replay(c)})}
fn report(status:Text,key:Text,n:Int,m:Int,s:Text,t:Text){#{status:status,key:key,n:n,m:m,s:s,t:t}}
fn classify<r>(c:Captured[Decision,!{r}]){
 handle {
  let d=resume(c);
  report("change",d.key,d.current,d.target,"","")
 } with {
  Catalog.Missing(p)=>{report("missing",p.key,0,0,"","")};
  Catalog.Ambiguous(p)=>{report("duplicate",p.key,p.count,0,"","")};
  Read.Unavailable(p)=>{if p.attempt<2 {report("retry",p.key,p.attempt+1,p.readyAfter,"","")} else {report("defer",p.key,p.attempt,p.readyAfter,"","")}};
  Read.Stale(p)=>{report("stale",p.key,p.requested,p.actual,"","")};
  Verify.Size(p)=>{report("size",p.key,p.expected,p.actual,"","")};
  Verify.Digest(p)=>{report("digest",p.key,0,0,p.expected,p.actual)};
  Plan.Conflict(p)=>{report("conflict",p.key,p.current,p.target,"","")};
  Plan.Already(p)=>{report("current",p.key,p.revision,p.revision,"","")};
 }
}
fn inspectAll(values){map(values,fun(c){classify(c)})}
`;
export const programs={precise:types+leaves+preciseWrappers+composition,broad:types+leaves+broadWrappers+composition};
export const sections={types,leaves,preciseWrappers,broadWrappers,composition};
// Fixture domain: supplied synthetic revision/digest/ready-after fields, no external lookups.
export const catalog=[
 {key:"good",revision:2,size:4,digest:"alpha",readyAfter:0},
 {key:"late",revision:2,size:4,digest:"alpha",readyAfter:3},
 {key:"duplicate",revision:2,size:4,digest:"alpha",readyAfter:0},
 {key:"duplicate",revision:3,size:5,digest:"beta",readyAfter:0},
 {key:"tiny",revision:1,size:1,digest:"tiny",readyAfter:0},
 {key:"delayed",revision:1,size:1,digest:"tiny",readyAfter:1}
];
const q=(key,revision=2,size=4,digest="alpha",attempt=0,current=0)=>({key,revision,size,digest,attempt,current});
export const fixtures=[];
for(const key of ["good","late","duplicate","missing"])for(const attempt of [0,1,2,3])for(const current of [0,2,3]){
 // Each batch intentionally mixes independent failure families in exact order.
 const rows=[q(key,2,4,"alpha",attempt,current),q("good",3,4,"alpha",attempt,current),
   q("good",2,5,"alpha",attempt,current),q("good",2,4,"wrong",attempt,current),q("good",2,4,"alpha",attempt,current)];
 if((attempt+current)%2)rows.reverse();
 fixtures.push({id:key+"-"+attempt+"-"+current,catalog,requests:rows});
}
const special=(id,requests,entries=catalog)=>fixtures.push({id,catalog:entries,requests});
special("empty",[]);
special("empty-catalog",[q("good")],[]);
special("priority",[q("duplicate",9,-1,"x",0,9),q("late",9,-1,"x",0,9),q("good",9,-1,"x",0,9),q("good",2,-1,"x",0,9),q("good",2,4,"x",0,9)]);
special("retry-not-performed",[q("late",2,4,"alpha",0,0),q("late",2,4,"alpha",2,0),q("late",2,4,"alpha",3,0)]);
special("delayed-current",[q("delayed",1,1,"tiny",0,1),q("delayed",1,1,"tiny",1,1),q("tiny",1,1,"tiny",0,0)]);
special("larger",Array.from({length:12},(_,i)=>q(i%3===0?"good":i%3===1?"late":"missing",2,4,"alpha",i%4,i%3)));
special("every-family",[q("missing"),q("duplicate"),q("late"),q("good",3),q("good",2,5),q("good",2,4,"x"),q("good",2,4,"alpha",0,3),q("good",2,4,"alpha",0,2),q("good")]);
const literal=x=>typeof x==="string"?JSON.stringify(x):typeof x==="number"?String(x):
 Array.isArray(x)?"["+x.map(literal).join(",")+"]":"#{"+Object.entries(x).map(([k,v])=>k+":"+literal(v)).join(",")+"}";
export function entry(f,mode="collect"){
 const c=f.catalog.length?literal(f.catalog):"empty<Entry>",rs=f.requests.length?literal(f.requests):"empty<Request>";
 const batch="batch(pipeline,"+c+","+rs+")";
 return "fn main(){let saved="+batch+";"+(mode==="replay"?"replayAll(saved)":"#{stored:saved,reports:inspectAll(saved)}")+"}";
}
