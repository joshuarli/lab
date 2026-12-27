use pipeline
type Case = {id: Str, source: Str, oracle: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
let budget = args[1].parse_int() ?? 0
for case in cases {
  let program = pipeline.compile(case.source)
  if !program.admitted {
    assert program.functions.is_empty() and program.reason != ""
    print json.encode({id:case.id,program:program,admitted:false,reason:program.reason,result:"",fuel:0})?
    continue
  }
  # Actual independently checked well-typed ordinary success or runtime
  # witnesses only. Checker-refused or scope-held inputs are never executed.
  if case.oracle not in ["success","runtime"] {
    print json.encode({id:case.id,program:program,admitted:true,reason:"unexpected-admission",result:"",fuel:0})?
    continue
  }
  assert pipeline.verify_program(program), case.id
  guard let cert = pipeline.generate_init(program) else { print f"missing cert:{case.id}"; exit 1 }
  assert pipeline.verify_init(program,cert), case.id
  let base = pipeline.execute_mode_with_fuel(program,"baseline",budget)
  for mode in ["baseline","cert","banked","combined"] {
    let got = pipeline.execute_mode_with_fuel(program,mode,budget)
    assert got == base, case.id
    let ordinary = pipeline.execute_mode(program,mode)
    assert ordinary == pipeline.execute_mode_with_fuel(program,mode,4096), case.id
    if budget == 4096 { assert ordinary == got, case.id }
    if budget == 16384 and ordinary.result.error != "step-limit" {
      assert ordinary.result == got.result and 4096 - ordinary.remaining == budget - got.remaining, case.id
    }
  }
  print json.encode({id:case.id,program:program,admitted:true,reason:"",result:if base.result.ok { pipeline.render(base.result.value)? } else { base.result.error },fuel:base.remaining,execution:base.result})?
}
