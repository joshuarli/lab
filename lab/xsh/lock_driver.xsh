##! Check the untouched suite and callers, then require a regression that distinguishes the parent.

type Trial = {stem: Str, files: Map[Str], parent: Str, tests: Str, checks: List[Str], independent: Str, regression: Str}
type Case = {event: Str, case_id: Str, outcome: Str}
type Finished = {event: Str, completed: Int, status: Int}

let trial = json.decode(args[0])?.require(Trial)?
let pair = json.decode(p"/task/solution.xsh".read_text()?)?.require(List[Str])?
guard pair.len() == 2 and pair[1].starts_with(trial.tests) else { exit 1 }
let suite = trial.stem + "_test.xsh"
let id = f"./{suite}::{trial.regression}"
for index in range(3) {
  tempdir room {
    for {key, value} in trial.files {
      let file = room / key
      file.write(value)
    }
    fp"{room}/xsht-config.ini".write("test_roots = .\nmodule_path = .\n")
    fp"{room}/{trial.stem}.xsh".write(if index == 2 { trial.parent } else { pair[0] })
    fp"{room}/{suite}".write(if index == 0 { trial.tests } else { pair[1] })
    let selection = if index == 0 {
      fp"{room}/independent_test.xsh".write(trial.independent)
      let callers = if trial.stem == "tool_lock" { ["install.xsh"] } else { [] }
      let verified = cd (room) { run.capture --text xsht check tool_lock.xsh tool_install.xsh @callers }?
      if !verified.status.ok {
        eprint $verified.stderr
        exit 1
      }
      [f"./{suite}", "./independent_test.xsh"]
    } else { ["--exact-id", id] }
    let ran = cd (room) { run.capture --text xsht test -j 1 --timeout 4s --events-jsonl run.jsonl @selection }?
    let log = room / "run.jsonl"
    if !log.exists() {
      eprint $ran.stdout
      eprint $ran.stderr
      exit 1
    }
    let rows = log.read_lines()?
    let finished = json.decode(rows[-1])?.require(Finished)?
    let count = if index == 0 { trial.checks.len() } else { 1 }
    guard finished.event == "run_finished" and finished.completed == count
        and ran.status.exited_with(finished.status) else {
      eprint $ran.stdout
      eprint $ran.stderr
      exit 1
    }
    if index == 0 {
      guard finished.status == 0 else {
        eprint $ran.stdout
        eprint $ran.stderr
        exit 1
      }
      for name in trial.checks { print (json.encode(name)?) }
    } else {
      let result = json.decode(rows[-2])?.require(Case)?
      guard result.event == "case_finished" and result.case_id == id
          and result.outcome in ["passed", "failed"]
          and finished.status == (if result.outcome == "passed" { 0 } else { 1 }) else { exit 1 }
      print (json.encode(result.outcome)?)
    }
  }
}
