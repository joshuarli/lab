use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
for case in json.read(fp"{args[0]}")?.require(List[Case])? {
  let program = pipeline.compile(case.source)
  let certificate = pipeline.generate_init(program)
  print (json.encode({id: case.id, program: program, certificate: certificate})?)
}
