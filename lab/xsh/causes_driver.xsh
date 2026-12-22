##! Require an additive Buildlib test that passes upstream and fails on each changed behavior.

type Trial = {parent: Str, variants: List[Str], test: Str, config: Str}
type Case = {event: Str, case_id: Str, outcome: Str}
type Finished = {event: Str, completed: Int, status: Int}

let trial = json.decode(args[0])?.require(Trial)?
let tests = p"/task/solution.xsh".read_text()?
guard tests.starts_with(trial.parent) else { exit 1 }
for index in range(trial.variants.len()) {
  tempdir root {
    let room = root / "src/buildlib/xsh"
    fp"{room}/fixtures".mkdir()
    fp"{root}/tests/xsh".mkdir()
    fp"{room}/check_graph_test.xsh".write(tests)
    fp"{room}/check_graph.xsh".write(trial.variants[index])
    fp"{room}/xsht-config.ini".write(trial.config)
    let ids = if index == 0 { [] } else { ["--exact-id", trial.test] }
    let ran = cd (room) { run.capture --text xsht test -j 1 --timeout 6s --events-jsonl results.jsonl @ids }?
    let log = room / "results.jsonl"
    if !log.exists() {
      eprint $ran.stdout
      eprint $ran.stderr
      exit 1
    }
    let rows = log.read_text()?.split("\n")
    let last = json.decode(rows[-2])?.require(Finished)?
    guard last.event == "run_finished" and ran.status.exited_with(last.status) else { exit 1 }
    if index == 0 {
      if last.status != 0 or last.completed != 12 {
        eprint $ran.stdout
        eprint $ran.stderr
        exit 1
      }
      print (json.encode("passed")?)
    } else {
      let result = json.decode(rows[-3])?.require(Case)?
      guard result.event == "case_finished" and result.case_id == trial.test and last.completed == 1 else { exit 1 }
      guard last.status == (if result.outcome == "failed" { 1 } else { 0 }) else { exit 1 }
      print (json.encode(result.outcome)?)
    }
  }
}
