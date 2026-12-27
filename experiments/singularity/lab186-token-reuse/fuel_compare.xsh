use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let input = json.read(fp"{args[0]}")?.require(List[Case])?
for case in input {
  let program = pipeline.compile(case.source)
  let result = [pipeline.execute_mode(program, mode) for mode in ["baseline","cert","banked","combined"]]
  print json.encode({id: case.id, program: program, results: result})?
}
