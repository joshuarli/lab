use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let cases = json.read(p"ci121-result-cases.json")?.require(List[Case])?
let valid = "pure main() -> Int { 1 }\nprint main()\n"
let alternate = "pure main() -> Int { 2 }\nprint main()\n"
let refused = "pure main() -> Int { unknown }\nprint main()\n"
let message = [case for case in cases if case.id == "unicode-message"][0]
let original = message.source
let changed = original.replace("é 雪", with: "ß 花")
assert original != changed and original.byte_len() == changed.byte_len()
for prepared in [false, true] {
  for mode in ["baseline", "cert", "banked", "combined"] {
    let a = pipeline.execute_source_batch(valid, mode, 3, prepared)
    let b = pipeline.execute_source_batch(alternate, mode, 3, prepared)
    let again = pipeline.execute_source_batch(valid, mode, 3, prepared)
    assert a == again
    for result in a.results { assert result.result.ok and result.result.value.integer == 1 }
    for result in b.results { assert result.result.ok and result.result.value.integer == 2 }
    let first = pipeline.execute_source_batch(original, mode, 3, prepared)
    let second = pipeline.execute_source_batch(changed, mode, 3, prepared)
    for result in first.results { assert pipeline.render(result.result.value)? + "\n" == message.reference_stdout }
    for result in second.results { assert pipeline.render(result.result.value)? + "\n" == message.reference_stdout.replace("é 雪", with: "ß 花") }
    let zero = pipeline.execute_source_batch(valid, mode, 0, prepared)
    let above = pipeline.execute_source_batch(valid, mode, 9, prepared)
    assert zero == above and !zero.admitted and zero.reason == "repeat-limit" and zero.results.is_empty()
  }
  let badmode = pipeline.execute_source_batch(valid, "invalid", 3, prepared)
  let badsource = pipeline.execute_source_batch(refused, "invalid", 3, prepared)
  assert badmode.admitted and !badsource.admitted
  for result in badmode.results { assert result.result.error == "unknown-mode" and result.remaining == 4096 }
  for result in badsource.results { assert result.result.error == "not-compiled" and result.remaining == 4096 }
}
print "source-owned fresh value/error, repeated fresh states, repeat bounds, source-before-mode precedence"
