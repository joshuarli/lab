use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
for case in json.read(fp"{args[0]}")?.require(List[Case])? {
  print (json.encode({id: case.id, plan: pipeline.projection_plan_report(case.source)?})?)
}
