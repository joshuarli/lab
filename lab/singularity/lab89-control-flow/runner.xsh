use pipeline

type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
var success = 0
var runtime = 0
var budget = 0
var refusals = 0
var holds = 0
var errors = 0
var partial = 0
var functions = 0
var instructions = 0
for case in cases {
  let program = pipeline.compile(case.source)
  if !program.admitted and (!program.functions.is_empty() or program.reason == "") { partial += 1; errors += 1; print f"partial refusal {case.id}" }
  if case.oracle == "hold" { holds += 1; continue }
  if case.oracle == "refuse" {
    refusals += 1
    if program.admitted { print f"wrong admission {case.id}"; errors += 1 }
    continue
  }
  if !program.admitted { print f"false refusal {case.id}:{program.reason}"; errors += 1; continue }
  functions += program.functions.len()
  for fn in program.functions { instructions += fn.code.len() }
  let result = pipeline.execute(program)
  if case.oracle == "success" {
    success += 1
    let stdout = if result.value.kind == "Bool" { f"{result.value.boolean}\n" } else { f"{result.value.integer}\n" }
    if !result.ok or stdout != case.reference_stdout { errors += 1; print f"wrong value {case.id} {stdout.trim()} error={result.error}" }
  } else if case.oracle == "budget" {
    budget += 1
    if result.ok or result.error != "step-limit" { errors += 1; print f"wrong budget {case.id}:got={result.error}" }
  } else {
    runtime += 1
    if result.ok or result.error != case.reference_error { errors += 1; print f"wrong runtime {case.id}:expected={case.reference_error} got={result.error}" }
  }
}
print f"cases={cases.len()} success={success} runtime_errors={runtime} budget={budget} refusals={refusals} holds={holds} functions={functions} instructions={instructions} errors={errors} partial={partial}"
exit 1 unless errors == 0
