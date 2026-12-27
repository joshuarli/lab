use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let cases=json.read(fp"{args[0]}")?.require(List[Case])?
for item in cases {
  let a=pipeline.execute_projection_batch(item.source,"cert",1)
  let b=pipeline.execute_projection_batch(item.source,"probe",1)
  let c=pipeline.execute_projection_batch(item.source,"replace",1)
  let budget=pipeline.projection_budget_observations(item.source)
  assert a.admitted==b.admitted and b.admitted==c.admitted
  assert a.reason==b.reason and b.reason==c.reason
  assert a.results[0].fuel==b.results[0].fuel and b.results==c.results
  assert a.results[0].materializations==0
  assert a.admitted==(item.oracle!="refuse")
  let result=a.results[0].fuel.result
  if a.admitted {
    if item.oracle=="success" {
      assert result.ok and pipeline.render(result.value)?+"\n"==item.reference_stdout
    } else {
      assert !result.ok and result.error==item.reference_error
    }
    if budget.complete {
      assert budget.baseline.len()==budget.probe.len() and budget.probe==budget.replacement
      for i in range(budget.baseline.len()) { assert budget.baseline[i].fuel==budget.probe[i].fuel }
    }
  }
  print (json.encode({id:item.id,cert:a,probe:b,replacement:c,budget:budget})?)
}
