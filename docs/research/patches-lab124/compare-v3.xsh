# Pure fictional data; output is only the result of the test.
type Job = {key: Str, current: Int, target: Int, blocked: Bool}
enum Choice { Changed(Str), Current(Job), Deferred(Job), Invalid(Str), Stopped(Str) }
enum Plan { Planned(List[Str]), PlanInvalid(Str), PlanStopped(Str) }
pure inspect(j: Job) -> Choice {
  if j.target < 0 { Invalid(j.key) } else if j.current == j.target { Current(j) } else if j.blocked { Deferred(j) } else if j.target == 99 { Stopped(j.key) } else { Changed(f"change:{j.key}") }
}
pure plan(jobs: List[Job]) -> Plan {
  var decisions: List[Str] = []
  for j in jobs {
    match inspect(j) {
      Changed(decision) => { decisions += [decision] }
      Current(same) => { decisions += [f"current:{same.key}"] }
      Deferred(waiting) => { decisions += [f"deferred:{waiting.key}"] }
      Invalid(key) => { return PlanInvalid(key) }
      Stopped(key) => { return PlanStopped(key) }
    }
  }
  Planned(decisions)
}
proc show_plan(label: Str, value: Plan) {
  match value {
    Planned(decisions) => { print f"{label}|ok|{decisions.join(",")}" }
    PlanInvalid(key) => { print f"{label}|fail|Plan.Invalid|{key}" }
    PlanStopped(key) => { print f"{label}|cancel|Plan.Stopped|{key}" }
  }
}
type Entry = {key: Str, expected: Int, seen: Int, desired: Int}
type Report = {same: Int, changes: List[Str]}
enum Difference { Edit(Str), Same(Entry), Conflict(Str) }
enum Reconciliation { Applied(Report), ReconcileConflict(Str) }
pure inspect_entry(e: Entry) -> Difference {
  if e.expected != e.seen { Conflict(e.key) } else if e.seen == e.desired { Same(e) } else { Edit(f"edit:{e.key}") }
}
pure reconcile(entries: List[Entry]) -> Reconciliation {
  var same = 0
  var changes: List[Str] = []
  for e in entries {
    match inspect_entry(e) {
      Edit(text) => { changes += [text] }
      Same(_) => { same += 1 }
      Conflict(key) => { return ReconcileConflict(key) }
    }
  }
  Applied(Report(same: same, changes: changes))
}
proc show_diff(label: Str, value: Reconciliation) {
  match value {
    Applied(report) => { print f"{label}|ok|{report.same}|{report.changes.join(",")}" }
    ReconcileConflict(key) => { print f"{label}|fail|Diff.Conflict|{key}" }
  }
}
let jobs = [Job(key:"a",current:1,target:1,blocked:false),Job(key:"b",current:1,target:2,blocked:false),
  Job(key:"c",current:1,target:2,blocked:true),Job(key:"d",current:4,target:4,blocked:true),
  Job(key:"e",current:2,target:3,blocked:false),Job(key:"f",current:0,target:1,blocked:true),
  Job(key:"g",current:0,target:0,blocked:false),Job(key:"h",current:9,target:8,blocked:false)]
let bad = Job(key:"i",current:0,target:-1,blocked:false)
let stop = Job(key:"j",current:0,target:99,blocked:false)
show_plan("schedule",plan(jobs))
show_plan("invalid",plan([jobs[0],bad,stop]))
show_plan("stopped",plan([jobs[0],stop,bad]))
show_plan("empty-plan",plan([]))
let entries = [Entry(key:"a",expected:1,seen:1,desired:1),Entry(key:"b",expected:3,seen:3,desired:4),
  Entry(key:"a",expected:5,seen:5,desired:5),Entry(key:"c",expected:2,seen:2,desired:7),
  Entry(key:"d",expected:0,seen:0,desired:0),Entry(key:"b",expected:8,seen:8,desired:9),
  Entry(key:"e",expected:2,seen:2,desired:2),Entry(key:"f",expected:3,seen:3,desired:2)]
let conflicts = [entries[0],entries[1],Entry(key:"c",expected:9,seen:2,desired:7),Entry(key:"d",expected:5,seen:0,desired:1)]
show_diff("reconcile",reconcile(entries))
show_diff("conflict",reconcile(conflicts))
show_diff("empty-diff",reconcile([]))
