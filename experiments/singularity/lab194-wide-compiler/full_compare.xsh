use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
var success = 0
var runtime = 0
var budget = 0
var refusals = 0
var holds = 0
var errors = 0
var compared = 0
for case in cases {
  let program = pipeline.compile(case.source)
  print json.encode({id: case.id, program: program})?
  if !program.admitted and (!program.functions.is_empty() or program.reason == "") {
    print f"partial refusal {case.id}"
    errors += 1
  }
  if case.oracle == "hold" { holds += 1; continue }
  if case.oracle == "refuse" {
    refusals += 1
    if program.admitted { errors += 1; print f"wrong admission {case.id}" }
    continue
  }
  if !program.admitted { errors += 1; print f"false refusal {case.id}:{program.reason}"; continue }
  let base = pipeline.execute_mode(program, "baseline")
  assert base == pipeline.execute_mode_with_fuel(program, "baseline", 4096), case.id
  assert base.result == pipeline.execute(program)
  for mode in ["cert", "banked", "combined"] {
    let got = pipeline.execute_mode(program, mode)
    assert got == pipeline.execute_mode_with_fuel(program, mode, 4096), case.id
    compared += 1
    if base != got {
      errors += 1
      print f"mode discrepancy {case.id} {mode} {json.encode(base)?} vs {json.encode(got)?}"
    }
  }
  let result = base.result
  if case.oracle == "success" {
    success += 1
    let stdout = pipeline.render(result.value)? + "\n"
    if !result.ok or stdout != case.reference_stdout { errors += 1; print f"wrong reference {case.id}:{stdout.trim()} error={result.error}" }
  } else if case.oracle == "budget" {
    budget += 1
    if result.ok or result.error != "step-limit" { errors += 1; print f"wrong budget {case.id}: {result.error}" }
  } else {
    runtime += 1
    if result.ok or result.error != case.reference_error { errors += 1; print f"wrong fault {case.id}:{result.error}" }
  }
}
print f"cases={cases.len()} success={success} runtime={runtime} budget={budget} refusals={refusals} holds={holds} exact_mode_comparisons={compared} errors={errors}"
exit 1 unless errors == 0
