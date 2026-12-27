use pipeline
type Case = {id: Str, source: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let program = pipeline.compile(case.source)
  if program.admitted {
    let outcome = pipeline.execute_mode(program, "baseline")
    print (json.encode({id: case.id, admitted: true, reason: "", count: program.functions.len(), result: if outcome.result.ok { pipeline.render(outcome.result.value)? } else { outcome.result.error }} )?)
  } else {
    assert program.functions.is_empty()
    print (json.encode({id: case.id, admitted: false, reason: program.reason, count: 0, result: ""})?)
  }
}
