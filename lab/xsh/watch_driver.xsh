##! Check the module against both DHCP callers, then grade behavior and the added regression separately.

type Trial = {tests: Str, checks: List[Str], independent: Str, fake: Str, legacy: Str, original: Str, migrated: Str}
type Case = {event: Str, case_id: Str, outcome: Str}
type Finished = {event: Str, completed: Int, status: Int}

let trial = json.decode(args[0])?.require(Trial)?
let pair = json.decode(p"/task/solution.xsh".read_text()?)?.require(List[Str])?
guard pair.len() == 2 and pair[1].starts_with(trial.tests) else { exit 1 }
tempdir consumer {
  fp"{consumer}/vmlib".mkdir()
  fp"{consumer}/vmlib/vm.xsh".write(pair[0])
  for text in [trial.original, trial.migrated] {
    fp"{consumer}/dhcp_vm_host.xsh".write(text)
    let checked = cd (consumer) { run.capture --text xsht check dhcp_vm_host.xsh }?
    if !checked.status.ok {
      eprint $checked.stderr
      exit 1
    }
  }
  print (json.encode("callers")?)
}
for index in range(3) {
  tempdir room {
    let tests = if index == 0 { trial.tests + "\n" + trial.independent } else { pair[1] }
    let cases = if index == 0 { trial.checks } else { ["test_watch_console_lines"] }
    fp"{room}/fixtures/vm".mkdir()
    fp"{room}/fixtures/vm/fake-qemu".write(trial.fake, mode: 0o755)
    fp"{room}/xsht-config.ini".write("test_roots = .\nmodule_path = .\n")
    fp"{room}/vm.xsh".write(if index == 2 { trial.legacy } else { pair[0] })
    fp"{room}/vm_test.xsh".write(tests)
    let ids = collect {
      for name in cases {
        yield "--exact-id"
        yield f"./vm_test.xsh::{name}"
      }
    }
    let ran = cd (room) { run.capture --text xsht test -j 1 --timeout 4s --events-jsonl run.jsonl @ids }?
    let log = room / "run.jsonl"
    if !log.exists() {
      eprint $ran.stdout
      eprint $ran.stderr
      exit 1
    }
    let rows = log.read_lines()?
    let finished = json.decode(rows[-1])?.require(Finished)?
    guard finished.event == "run_finished" and finished.completed == cases.len()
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
      for name in cases { print (json.encode(name)?) }
    } else {
      let result = json.decode(rows[-2])?.require(Case)?
      guard result.event == "case_finished" and result.case_id == "./vm_test.xsh::test_watch_console_lines"
          and result.outcome in ["passed", "failed"]
          and finished.status == (if result.outcome == "passed" { 0 } else { 1 }) else { exit 1 }
      print (json.encode(result.outcome)?)
    }
  }
}
