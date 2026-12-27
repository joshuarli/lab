use pipeline
type Case = {id: Str, source: Str, oracle: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let program = pipeline.compile(case.source)
  print json.encode({id: case.id, program: program})?
}
