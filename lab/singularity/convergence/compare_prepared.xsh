use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
var comparisons = 0
var executed = 0
var refusals = 0
var holds = 0
for case in cases {
  if case.oracle == "hold" { holds += 1; continue }
  for mode in ["baseline", "cert", "banked", "combined"] {
    let each = pipeline.execute_source_batch(case.source, mode, 3, false)
    let once = pipeline.execute_source_batch(case.source, mode, 3, true)
    assert each == once
    assert once.results.len() == 3
    comparisons += 3
    if case.oracle == "refuse" {
      assert !once.admitted and once.reason != ""
      for result in once.results { assert !result.result.ok and result.result.error == "not-compiled" and result.remaining == 4096 }
      refusals += 1
      continue
    }
    assert once.admitted
    for result in once.results {
      if case.oracle == "success" {
        assert result.result.ok
        assert pipeline.render(result.result.value)? + "\n" == case.reference_stdout
      } else if case.oracle == "budget" {
        assert !result.result.ok and result.result.error == "step-limit" and result.remaining == 0
      } else {
        assert !result.result.ok and result.result.error == case.reference_error
      }
      assert result == once.results[0]
      executed += 1
    }
  }
}
print f"cases={cases.len()} mode_comparisons={comparisons} executed={executed} refusals={refusals} holds={holds}"
