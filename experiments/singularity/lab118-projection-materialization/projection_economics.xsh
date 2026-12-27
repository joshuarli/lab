use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let cases=json.read(fp"{args[0]}")?.require(List[Case])?
let mode=args[1]
let repetitions=args[2].parse_int() ?? 0
var count=0
var fuel=0
var builds=0
for item in cases {
  let observed=pipeline.execute_projection_batch(item.source,mode,repetitions)
  assert observed.admitted and observed.results.len()==repetitions
  for outcome in observed.results {
    assert outcome.fuel.result.ok and pipeline.render(outcome.fuel.result.value)?+"\n"==item.reference_stdout
    count+=1
    fuel+=outcome.fuel.remaining
    builds+=outcome.materializations
  }
}
print f"cases={cases.len()} executions={count} fuel={fuel} eligible_build_reach={builds}"
