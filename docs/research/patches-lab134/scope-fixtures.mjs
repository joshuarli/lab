// Same fictional pure outcomes; all observations are synthetic notes.
const labels=`outcome Flow.A Int; outcome Flow.B Int; outcome Flow.C Int;
fn choose(n){if n==0 {raise Flow.A(n)} else {if n==1 {raise Flow.B(n)} else {if n==2 {raise Flow.C(n)} else {n*1}}}}
fn late(){let logged=note("later"); 9}
fn sum(x,y){x*1+y*1}
`;
const v2labels=labels.replace("Flow.A Int","Flow.A alt Int").replace("Flow.B Int","Flow.B fail Int").replace("Flow.C Int","Flow.C cancel Int");
const arms=Object.freeze({
 selector:{
  one:`fn selected(){ensure {choose(0)} on Flow.A {note("selected")} always {note("always")}}`,
  two:`fn bypassed(){ensure {choose(0)} on Flow.B {note("selected")} always {note("always")}}`,
  both:`fn both(f,n){ensure {f(n)} on Flow.A,Flow.C {note("selected")} always {note("always")}}`,
  nested:`fn nested(){ensure {ensure {choose(0)} on Flow.A {note("inner")} always {note("inner-always")}} on Flow.A {note("outer")} always {note("outer-always")}}`,
  recovered:`fn recovered(){handle {ensure {choose(0)} on Flow.A {note("selected")} always {note("always")}} with {Flow.A(v)=>{let recoveredLog=note("recovered");v+1};}}`,
  reclassified:`fn reclassified(){ensure {handle {choose(0)} with {Flow.A(p)=>{raise Flow.B(p+7)};}} on Flow.B {note("new")} always {note("always")}}`,
  eager:`fn eager(){ensure {sum(choose(0),late())} on Flow.A {note("selected")} always {note("always")}}`,
  mapStop:`fn mapStop(){ensure {map([0,1,2],fun(n){let logged=note("visit");choose(n)})} on Flow.A {note("selected")} always {note("always")}}`
 },
 core:{
  one:`fn selected(){ensure {handle {choose(0)} with {Flow.A(v)=>{let ran=note("selected");raise Flow.A(v)};}} always {note("always")}}`,
  two:`fn bypassed(){ensure {handle {choose(0)} with {Flow.B(v)=>{let ran=note("selected");raise Flow.B(v)};}} always {note("always")}}`,
  both:`fn both(f,n){ensure {handle {f(n)} with {Flow.A(a)=>{let ran=note("selected");raise Flow.A(a)};Flow.C(c)=>{let ran=note("selected");raise Flow.C(c)};}} always {note("always")}}`,
  nested:`fn nested(){ensure {handle {ensure {handle {choose(0)} with {Flow.A(v)=>{let ran=note("inner");raise Flow.A(v)};}} always {note("inner-always")}} with {Flow.A(v)=>{let ran=note("outer");raise Flow.A(v)};}} always {note("outer-always")}}`,
  recovered:`fn recovered(){handle {ensure {handle {choose(0)} with {Flow.A(v)=>{let ran=note("selected");raise Flow.A(v)};}} always {note("always")}} with {Flow.A(v)=>{let recoveredLog=note("recovered");v+1};}}`,
  reclassified:`fn reclassified(){ensure {handle {handle {choose(0)} with {Flow.A(p)=>{raise Flow.B(p+7)};}} with {Flow.B(p)=>{let ran=note("new");raise Flow.B(p)};}} always {note("always")}}`,
  eager:`fn eager(){ensure {handle {sum(choose(0),late())} with {Flow.A(v)=>{let ran=note("selected");raise Flow.A(v)};}} always {note("always")}}`,
  mapStop:`fn mapStop(){ensure {handle {map([0,1,2],fun(n){let logged=note("visit");choose(n)})} with {Flow.A(v)=>{let ran=note("selected");raise Flow.A(v)};}} always {note("always")}}`
 }
});
// V2 global A is alt, C simulated cancel. Local policy differing from defaults
// requires exact handler/rethrow anyway. This V2 reference has actual same behavior.
export const scopeSources=Object.fromEntries(Object.entries(arms).map(([arm,parts])=>[arm,labels+Object.values(parts).join("\n")+`
fn matched(){both(choose,2)}
fn unmatched(){both(choose,1)}
fn success(){both(choose,5)}
`]));
export const scopeV2=v2labels+Object.values(arms.core).join("\n")+`
fn matched(){both(choose,2)}
fn unmatched(){both(choose,1)}
fn success(){both(choose,5)}
`;
// Explicit caller report adapters: classifications are ordinary values,
// NOT a hidden test runner projection. V2 returns class on transfers globally.
export const planReports=`
fn reportPlan(f){
  handle {
    let decisions=f();
    #{kind:"ok",label:"",payload:"",decisions:decisions}
  } with {
    Plan.Invalid(k)=>{#{kind:"fail",label:"Plan.Invalid",payload:k,decisions:empty<Text>}};
    Plan.Stopped(k)=>{#{kind:"cancel",label:"Plan.Stopped",payload:k,decisions:empty<Text>}};
  }
}
fn reportMain(){reportPlan(main)}
fn reportInvalid(){reportPlan(invalid)}
fn reportStopped(){reportPlan(stopped)}
fn reportNone(){reportPlan(none)}
`;
export const typedDiffReports=`
fn reportDiff<r>(f:()->Report !{r}){
  handle {
    let r = f();
    #{kind:"ok",label:"",payload:"",same:r.same,changes:r.changes}
  } with {
    Diff.Conflict(k)=>{#{kind:"fail",label:"Diff.Conflict",payload:k,same:0,changes:empty<Text>}};
  }
}
fn reportMain(){reportDiff(main)}
fn reportConflict(){reportDiff(conflict)}
fn reportNone(){reportDiff(none)}
`;
export const labels3=["Flow.A","Flow.B","Flow.C"];
export const subsets=Array.from({length:8},(_,i)=>labels3.filter((_,j)=>i&(1<<j)));
export function finiteSource(arm,selected,possible,n){
 const declared=labels3.map(l=>"outcome "+l+" Int;").join("");
 const callback="fn pick(x){"+possible.reduceRight((body,label,i)=>"if x=="+i+" {raise "+label+"(x)} else {"+body+"}","x*1")+"}";
 const body=arm==="selector"?
  "ensure {f(x)} "+(selected.length?"on "+selected.join(",")+" {note(\"selected\")} ":"")+"always {note(\"always\")}" :
  "ensure {"+(selected.length?"handle {f(x)} with {"+selected.map((l,i)=>l+"(v"+i+")=>{let ran=note(\"selected\");raise "+l+"(v"+i+")};").join("")+"}":"f(x)")+"} always {note(\"always\")}";
 return declared+callback+"fn wrapper(f,x){"+body+"} fn main(){wrapper(pick,"+n+")}";
}
