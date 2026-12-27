// Fictional pure build scheduling and record comparison data only.
export const scheduler=`
type Job = {key:Text,current:Int,target:Int,blocked:Bool};
outcome Plan.Current alt Job;
outcome Plan.Invalid fail Text;
outcome Plan.Deferred alt Job;
outcome Plan.Stopped cancel Text;
fn identity(x){x}
fn inspect(j:Job){
  if j.target < 0 {raise Plan.Invalid(j.key)} else {
    if j.current==j.target {raise Plan.Current(j)} else {
      if j.blocked {raise Plan.Deferred(j)} else {
        if j.target==99 {raise Plan.Stopped(j.key)} else {"change:"+j.key}
      }
    }
  }
}
fn normalize(f,j){
  handle {f(j)} with {
    Plan.Current(same)=>{"current:"+same.key};
    Plan.Deferred(waiting)=>{"deferred:"+waiting.key};
  }
}
fn plan(f,jobs){map(jobs,fun(job){identity(normalize(f,job))})}
fn main(){plan(inspect,[#{key:"a",current:1,target:1,blocked:false},#{key:"b",current:1,target:2,blocked:false},
  #{key:"c",current:1,target:2,blocked:true},#{key:"d",current:4,target:4,blocked:true},
  #{key:"e",current:2,target:3,blocked:false},#{key:"f",current:0,target:1,blocked:true},
  #{key:"g",current:0,target:0,blocked:false},#{key:"h",current:9,target:8,blocked:false}])}
fn invalid(){plan(inspect,[#{key:"a",current:1,target:1,blocked:false},#{key:"i",current:0,target:-1,blocked:false},
  #{key:"j",current:0,target:99,blocked:false}])}
fn stopped(){plan(inspect,[#{key:"a",current:1,target:1,blocked:false},#{key:"j",current:0,target:99,blocked:false},
  #{key:"i",current:0,target:-1,blocked:false}])}
fn none(){plan(inspect,empty<Job>)}
`;
export const reconciliation=`
type Entry = {key:Text,expected:Int,seen:Int,desired:Int};
type Report={same:Int,changes:[Text]};
outcome Diff.Same alt Entry;
outcome Diff.Conflict fail Text;
fn diff(e:Entry){
  if e.expected!=e.seen {raise Diff.Conflict(e.key)} else {
    if e.seen==e.desired {raise Diff.Same(e)} else {"edit:"+e.key}
  }
}
fn apply(f,x){f(x)}
fn step(f,report:Report,e){
  handle {
    let edit=apply(f,e);
    #{same:report.same,changes:append(report.changes,edit)}
  } with {Diff.Same(old)=>{#{same:report.same+1,changes:report.changes}};}
}
fn reconcile(f,entries){fold(entries,#{same:0,changes:empty<Text>},fun(report,e){step(f,report,e)})}
fn main(){reconcile(diff,[#{key:"a",expected:1,seen:1,desired:1},#{key:"b",expected:3,seen:3,desired:4},
  #{key:"a",expected:5,seen:5,desired:5},#{key:"c",expected:2,seen:2,desired:7},
  #{key:"d",expected:0,seen:0,desired:0},#{key:"b",expected:8,seen:8,desired:9},
  #{key:"e",expected:2,seen:2,desired:2},#{key:"f",expected:3,seen:3,desired:2}])}
fn conflict(){reconcile(diff,[#{key:"a",expected:1,seen:1,desired:1},
  #{key:"b",expected:3,seen:3,desired:4},#{key:"c",expected:9,seen:2,desired:7},
  #{key:"d",expected:5,seen:0,desired:1}])}
fn none(){reconcile(diff,empty<Entry>)}
`;
export const jobs=[["a",1,1,false],["b",1,2,false],["c",1,2,true],["d",4,4,true],["e",2,3,false],["f",0,1,true],["g",0,0,false],["h",9,8,false]];
export const invalidJobs=[["a",1,1,false],["i",0,-1,false],["j",0,99,false]];
export const stoppedJobs=[["a",1,1,false],["j",0,99,false],["i",0,-1,false]];
export const entries=[["a",1,1,1],["b",3,3,4],["a",5,5,5],["c",2,2,7],["d",0,0,0],["b",8,8,9],["e",2,2,2],["f",3,3,2]];
export const conflicts=[["a",1,1,1],["b",3,3,4],["c",9,2,7],["d",5,0,1]];
// Independent reference, not a rewrite or evaluator helper.
export function planReference(rows){
 const decisions=[];
 for(const [key,current,target,blocked] of rows){
  if(target<0)return ["fail","Plan.Invalid",key];
  if(current===target)decisions.push("current:"+key);
  else if(blocked)decisions.push("deferred:"+key);
  else if(target===99)return ["cancel","Plan.Stopped",key];
  else decisions.push("change:"+key);
 }
 return ["ok",decisions];
}
export function reconcileReference(rows){
 let same=0;const changes=[];
 for(const [key,expected,seen,desired] of rows){
  if(expected!==seen)return ["fail","Diff.Conflict",key];
  if(seen===desired)same++;else changes.push("edit:"+key);
 }
 return ["ok",{same:String(same),changes}];
}
