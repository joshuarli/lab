use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let cases=json.read(p"projection-data32.json")?.require(List[Case])?
fp"{args[1]}".write("ready")?
for case in cases {
  let out=pipeline.execute_projection_batch(case.source,args[0],8)
  assert out.admitted and out.results.len()==8
}
print "completed"
