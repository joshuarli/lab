// Independent textual examples and expected output; no external state.
export const scheduler = `
type Job = {id:Int, current:Int, target:Int};
type Decision = {id:Int, action:Text, revision:Int};
outcome Plan.Current alt Job;
outcome Plan.Invalid fail {id:Int,target:Int};
fn choose(job:Job) -> Decision {
  if job.target < 0 { raise Plan.Invalid(#{id:job.id,target:job.target}) } else {
    if job.current == job.target { raise Plan.Current(job) } else {
      #{id:job.id,action:"changed",revision:job.target}
    }
  }
}
fn recoverCurrent<r>(chooseOne:(Job)->Decision !{r}, job:Job) -> Decision {
  handle { chooseOne(job) } with {
    Plan.Current(same) => { #{id:same.id,action:"current",revision:same.current} };
  }
}
fn schedule(jobs:[Job]) -> [Decision] {
  map(jobs, fun(job:Job)->Decision { recoverCurrent(choose,job) })
}
fn main() -> [Decision] {
  schedule([#{id:1,current:4,target:4},#{id:2,current:1,target:3},#{id:3,current:7,target:8},
    #{id:4,current:0,target:0},#{id:5,current:4,target:3}])
}
fn failing() -> [Decision] {
  schedule([#{id:1,current:4,target:4},#{id:2,current:1,target:3},#{id:3,current:7,target:-1},
    #{id:4,current:0,target:0}])
}
fn classifyBad() -> [Decision] {
  handle { failing() } with {
    Plan.Invalid(bad) => { [#{id:bad.id,action:"invalid",revision:bad.target}] };
  }
}
fn none() -> [Decision] { schedule(empty<Job>) }
`;
export const reconciliation = `
type Entry = {key:Text, expected:Int, seen:Int, desired:Int};
type Report = {unchanged:Int, edits:[Entry]};
outcome Diff.Same alt Entry;
outcome Diff.Conflict fail {key:Text,expected:Int,seen:Int};
fn inspect(item:Entry) -> Entry {
  if item.seen != item.expected { raise Diff.Conflict(#{key:item.key,expected:item.expected,seen:item.seen}) } else {
    if item.seen == item.desired { raise Diff.Same(item) } else { item }
  }
}
fn reconcile<r>(inspectOne:(Entry)->Entry !{r}, items:[Entry]) -> Report {
  fold(items, #{unchanged:0,edits:empty<Entry>},
    fun(report:Report,item:Entry)->Report {
      handle {
        let edit = inspectOne(item);
        #{unchanged:report.unchanged,edits:append(report.edits,edit)}
      } with {
        Diff.Same(same) => { #{unchanged:report.unchanged+1,edits:report.edits} };
      }
    })
}
fn main() -> Report {
  reconcile(inspect,[#{key:"a",expected:1,seen:1,desired:1},#{key:"b",expected:3,seen:3,desired:4},
    #{key:"a",expected:5,seen:5,desired:5},#{key:"c",expected:2,seen:2,desired:7}])
}
fn conflict() -> Report {
  reconcile(inspect,[#{key:"a",expected:1,seen:1,desired:1},#{key:"b",expected:3,seen:3,desired:4},
    #{key:"c",expected:9,seen:2,desired:7}])
}
fn none() -> Report { reconcile(inspect,empty<Entry>) }
`;
export const order = `
outcome Flow.First fail Int;
outcome Flow.Second fail Int;
outcome Flow.Current alt Int;
outcome Flow.Stop cancel Int;
fn pair(x:Int,y:Int) -> Int { x+y }
fn late() -> Int { let logged = note("later"); raise Flow.Second(2) }
fn main() -> Int { pair(raise Flow.First(1),late()) }
fn cleaned() -> Int {
  ensure { let logged = note("body"); raise Flow.First(1) }
    onfail { note("onfail") } always { note("always") }
}
fn alternative() -> Int {
  ensure { raise Flow.Current(7) }
    onfail { note("onfail") } always { note("always") }
}
fn canceled() -> Int {
  ensure { raise Flow.Stop(9) }
    onfail { note("onfail") } always { note("always") }
}
fn succeed() -> Int {
  ensure { 4 } onfail { note("onfail") } always { note("always") }
}
fn nested() -> Int {
  handle {
    ensure { raise Flow.First(6) } onfail { note("inner-fail") } always { note("inner-always") }
  } with {
    Flow.First(n) => { let logged = note("handle"); n+1 };
  }
}
fn exactLabel() -> Int {
  handle { if false { raise Flow.Second(1) } else { raise Flow.First(2) } } with {
    Flow.Second(n) => { n };
  }
}
fn rethrow() -> Int {
  handle { raise Flow.First(7) } with { Flow.First(n) => { raise Flow.First(n+1) }; }
}
`;
export const callbacks = `
outcome R.A alt Int;
outcome R.B fail Int;
fn fa(x:Int)->Int { if x == 0 { raise R.A(x) } else { x } }
fn fb(x:Int)->Int { if x == 0 { raise R.B(x) } else { x+1 } }
fn shared<r>(f:(Int)->Int !{r},g:(Int)->Int !{r},x:Int)->Int {
  handle { f(x)+g(x) } with { R.A(n) => { n }; }
}
fn handleTwice<q>(f:(Int)->Int !{q},x:Int)->Int {
  handle { f(x)+shared(f,f,x) } with { R.A(n) => { n }; }
}
fn closed(f:(Int)->Int !{R.A,R.B},x:Int)->Int { f(x) }
fn main()->Int { shared(fa,fb,2) }
fn zero()->Int { shared(fa,fb,0) }
fn other()->Int { shared(fb,fa,0) }
fn nested()->Int { handleTwice(fa,0) }
fn narrowed()->Int { closed(fa,1) }
`;
export const payload = `
outcome Data.Report alt {job:Text, steps:[Int], detail:{valid:Bool, count:Int}};
fn report()->Int {
  raise Data.Report(#{job:"a",steps:[1,2,3],detail:#{valid:true,count:3}})
}
fn main()->Int {
  handle { report() } with { Data.Report(r) => { len(r.steps)+r.detail.count }; }
}
`;
