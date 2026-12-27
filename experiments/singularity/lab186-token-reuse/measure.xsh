use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let input = json.read(fp"{args[0]}")?.require(List[Case])?
let arm = args[1]
var total_instructions = 0
var admitted = 0
var fuel = 0
for case in input {
  let program = pipeline.compile(case.source)
  if program.admitted { admitted += 1 }
  for fn in program.functions { total_instructions += fn.code.len() }
  if arm == "whole" {
    let result = pipeline.execute_mode(program,"cert")
    fuel += result.remaining
  }
}
print f"cases={input.len()} admitted={admitted} instructions={total_instructions} fuel={fuel} arm={arm}"
