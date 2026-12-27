use pipeline
let direct = pipeline.compile("pure main() -> Int { 1 }\nprint main()\n")
let nested = pipeline.compile("pure first() -> Int { 1 }\npure main() -> Int { first() }\nprint main()\n")
assert direct.admitted and nested.admitted
assert direct.functions[0].code.len() == 2 and nested.functions[0].code.len() == 2 and nested.functions[1].code.len() == 2
for mode in ["baseline", "cert", "banked", "combined"] {
  for invalid in [- 1, 0, 16385, 9223372036854775807] {
    let got = pipeline.execute_mode_with_fuel(direct, mode, invalid)
    assert !got.result.ok and got.result.error == "fuel-limit" and got.remaining == 0
  }
  for pair in [[1,2,3], [3,4,5]] {
    let program = if pair[0] == 1 { direct } else { nested }
    let low = pipeline.execute_mode_with_fuel(program, mode, pair[0])
    let exact = pipeline.execute_mode_with_fuel(program, mode, pair[1])
    let high = pipeline.execute_mode_with_fuel(program, mode, pair[2])
    assert !low.result.ok and low.result.error == "step-limit" and low.remaining == 0
    assert exact.result.ok and exact.result.value.integer == 1 and exact.remaining == 0
    assert high.result.ok and high.result.value.integer == 1 and high.remaining == 1
    let max = pipeline.execute_mode_with_fuel(program, mode, 16384)
    assert max.result.ok and max.result.value.integer == 1 and max.remaining == 16384 - pair[1]
    assert pipeline.execute_mode_with_fuel(program, mode, 4096) == pipeline.execute_mode(program, mode)
  }
}
print "four modes: invalid bounds, both direct and nested source PC boundaries, explicit default and maximum exact"
