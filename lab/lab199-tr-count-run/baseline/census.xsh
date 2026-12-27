use pipeline
type Case = {id: Str, source: Str, oracle: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let program = pipeline.compile(case.source)
  if !program.admitted {
    assert program.functions.is_empty() and program.reason != ""
    print json.encode({id: case.id, admitted: false, reason: program.reason, count: 0, checked: false, result: ""})?
    continue
  }
  assert pipeline.verify_program(program) and pipeline.generate_init(program) != null
  if case.oracle != "success" {
    print json.encode({id: case.id, admitted: true, reason: "", count: program.functions.len(), checked: true, result: "not-executed"})?
    continue
  }
  let got = pipeline.execute_mode(program, "baseline")
  assert got == pipeline.execute_mode_with_fuel(program, "baseline", 4096)
  print json.encode({id: case.id, admitted: true, reason: "", count: program.functions.len(), checked: true, result: if got.result.ok { pipeline.render(got.result.value)? } else { got.result.error }})?
}
