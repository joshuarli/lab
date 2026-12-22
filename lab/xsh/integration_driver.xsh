##! Check a complete Buildlib file and run exact historical tests before calling the edited function.

type Trial = {name: Str, files: Map[Str], tests: List[Str], external: Bool, caller: Str, inputs: Str}
let trial = json.decode(args[0])?.require(Trial)?
tempdir room {
  for {key, value} in trial.files {
    let file = room / key
    file.parent().mkdir()
    file.write(value)
  }
  let file = room / trial.name
  let source = p"/task/solution.xsh".read_text()?
  file.write(source)
  let checked = cd (room) { run.capture --text xsht check $trial.name }?
  if !checked.status.ok {
    eprint $checked.stderr
    exit checked.status.exit_code()?
  }
  let ids = collect {
    for id in trial.tests {
      yield "--exact-id"
      yield id
    }
  }
  let tests = cd (room) { run.capture --text xsht test -j 1 --timeout 8s @ids }?
  if !tests.status.ok {
    eprint $tests.stdout
    eprint $tests.stderr
    exit tests.status.exit_code()?
  }

  if trial.external {
    let caller = room / "main.xsh"
    caller.write(trial.caller)
    run xsh $caller -- $trial.inputs
  } else {
    # Invoke private helpers in file scope and finish before the CLI's own main runs.
    file.write(source + "\n" + trial.caller + "\nexit 0\n")
    run xsh $file -- $trial.inputs
  }
}
