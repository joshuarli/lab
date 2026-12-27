use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let cases = json.read(p"fleet-bytes-cases.json")?.require(List[Case])?
let once = args[0] == "once"
fp"{args[1]}".write("ready")?
for case in cases {
  let out = pipeline.execute_source_batch(case.source, "combined", 8, once)
  assert out.admitted and out.results.len() == 8
}
print "completed"
