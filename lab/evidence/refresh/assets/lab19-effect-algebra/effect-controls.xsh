pure length_original(text: Str, count: Int) -> Int {
  var sum = 0
  for i in range(0, count) { sum += text.byte_len() }
  sum
}
pure length_hoisted(text: Str, count: Int) -> Int {
  let cached = text.byte_len()
  var sum = 0
  for i in range(0, count) { sum += cached }
  sum
}
pure bytes_original(bytes: Bytes) -> Int {
  let view = bytes[1..3]
  var sum = 0
  for i in range(0, 3) { sum += view.len() }
  sum
}
pure bytes_hoisted(bytes: Bytes) -> Int {
  let view = bytes[1..3]
  let cached = view.len()
  var sum = 0
  for i in range(0, 3) { sum += cached }
  sum
}
pure mutated_length(count: Int) -> Int {
  var text = "a"
  var sum = 0
  for i in range(0, count) { sum += text.byte_len(); text += "é" }
  sum
}
pure invalid_mutated_hoist(count: Int) -> Int {
  var text = "a"
  let cached = text.byte_len()
  var sum = 0
  for i in range(0, count) { sum += cached; text += "é" }
  sum
}
pure skipped_division(a: Int, b: Int, count: Int) -> Int {
  var sum = 0
  for i in range(0, count) { sum += a / b }
  sum
}
pure invalid_partial_hoist(a: Int, b: Int, count: Int) -> Int {
  let cached = a / b
  var sum = 0
  for i in range(0, count) { sum += cached }
  sum
}
pure repeated_division(a: Int, b: Int) -> List[Int] {
  let first = a / b
  [first, a / b]
}
pure reused_division(a: Int, b: Int) -> List[Int] {
  let first = a / b
  [first, first]
}
pure original_fault_order(a: Int, z: Int, maximum: Int, one: Int) -> List[Int] {
  let first = a / z
  let second = maximum + one
  [first, second]
}
pure invalid_fault_order(a: Int, z: Int, maximum: Int, one: Int) -> List[Int] {
  let second = maximum + one
  let first = a / z
  [first, second]
}
pure short_circuit(a: Int, b: Int, guard_value: Bool) -> Bool {
  guard_value and a / b > 0
}
var cleanup_trace: List[Str] = []
proc err_source() [error] -> Result[Int] {
  defer { cleanup_trace += ["defer"] }
  cleanup_trace += ["failure"]
  fail "ordered failure"
}
proc propagate_failure() [error] -> Result[Int] {
  defer { cleanup_trace += ["outer-defer"] }
  cleanup_trace += ["enter"]
  err_source()?
}
let mode = args[0]
let a = args[1].parse_int() ?? -1
let b = args[2].parse_int() ?? -1
if mode == "success" {
  for t in ["", "abc", "é髙"] {
    for n in [0, 1, 3] {
      assert length_original(t, n) == length_hoisted(t, n)
      assert length_hoisted(t, n) == t.byte_len() * n
    }
  }
  assert bytes_original(b"abcd") == 6
  assert bytes_hoisted(b"abcd") == 6
  assert mutated_length(3) == 9
  assert invalid_mutated_hoist(3) == 3
  assert skipped_division(a, 0, 0) == 0
  assert !short_circuit(a, 0, false)
  assert repeated_division(a, b) == [3, 3]
  assert reused_division(a, b) == [3, 3]
  let caught = propagate_failure()
  assert caught is Err(_)
  cleanup_trace += ["caught"]
  assert cleanup_trace == ["enter", "failure", "defer", "outer-defer", "caught"]
  print "length:0,3,5; bytes-view:6; mutation:9!=3; skipped:0; short-circuit:false; reuse:3,3"
  print cleanup_trace.join(",")
} else if mode == "partial-hoist" {
  print invalid_partial_hoist(a, b, 0)
} else if mode == "original-first-fault" {
  print original_fault_order(a, b, 9223372036854775807, 1)[0]
} else if mode == "invalid-first-fault" {
  print invalid_fault_order(a, b, 9223372036854775807, 1)[0]
} else if mode == "repeat-fault" {
  print repeated_division(a, b)[0]
} else if mode == "reuse-fault" {
  print reused_division(a, b)[0]
} else { assert false }
