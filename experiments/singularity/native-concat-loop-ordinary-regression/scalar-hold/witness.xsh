error ScalarProbe = First(value: Int, ready: Bool) | Second(value: Int, ready: Bool)

pure direct_value(problem: ScalarProbe) -> Int { problem.value }
pure direct_ready(problem: ScalarProbe) -> Bool { problem.ready }

pure make_probe(value: Int, ready: Bool) -> ScalarProbe {
  if ready { ScalarProbe.First(value: value, ready: ready) } else { ScalarProbe.Second(value: value, ready: ready) }
}

pure computed_value(value: Int, ready: Bool) -> Int { make_probe(value, ready).value }
pure computed_ready(value: Int, ready: Bool) -> Bool { make_probe(value, ready).ready }

proc main() [io] {
  let first = ScalarProbe.First(value: 12, ready: true)
  let second = ScalarProbe.Second(value: -7, ready: false)
  print direct_value(first)
  print direct_ready(first)
  print direct_value(second)
  print direct_ready(second)
  print computed_value(41, false)
  print computed_ready(41, false)
  print computed_value(-9, true)
  print computed_ready(-9, true)
}
