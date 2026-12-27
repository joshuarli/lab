use pipeline
type Case = {id: Str, source: Str, oracle: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
let budget = args[1].parse_int() ?? 0
for case in cases {
  let program = pipeline.compile(case.source)
  if case.oracle == "refuse" {
    # Never execute a source that the independently pinned checker refused.
    assert !program.admitted and program.functions.is_empty(), case.id
    print json.encode({id: case.id, program: program, admitted: false, reason: program.reason, result: "", fuel: 0})?
    continue
  }
  if !program.admitted {
    assert program.functions.is_empty()
    print json.encode({id: case.id, program: program, admitted: false, reason: program.reason, result: "", fuel: 0})?
    continue
  }
  assert pipeline.verify_program(program) and pipeline.generate_init(program) != null
  let base = pipeline.execute_mode_with_fuel(program,"baseline",budget)
  for mode in ["baseline","cert","banked","combined"] {
    let got = pipeline.execute_mode_with_fuel(program, mode, budget)
    assert got == base, case.id
    let ordinary = pipeline.execute_mode(program, mode)
    if budget == 4096 { assert got == ordinary, case.id }
    if budget == 16384 {
      if ordinary.result.ok {
        assert got.result == ordinary.result and budget - got.remaining == 4096 - ordinary.remaining, case.id
      } else if ordinary.result.error == "step-limit" and got.result.ok {
        let consumed = budget - got.remaining
        assert consumed > 4096
        let exact = pipeline.execute_mode_with_fuel(program, mode, consumed)
        let one_less = pipeline.execute_mode_with_fuel(program, mode, consumed - 1)
        assert exact.result == got.result and exact.remaining == 0 and !one_less.result.ok and one_less.result.error == "step-limit" and one_less.remaining == 0, case.id
      }
    }
  }
  print json.encode({id: case.id, program: program, admitted: true, reason: "", result: if base.result.ok { pipeline.render(base.result.value)? } else { base.result.error }, fuel: base.remaining, execution: base.result})?
}
