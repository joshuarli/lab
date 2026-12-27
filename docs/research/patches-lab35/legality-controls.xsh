enum Kind { Word, Other }
type Cursor = {kind: Kind, text: Str, context: Int, history: List[Int]}
var trace: List[Str] = []

pure follows(state: Cursor) -> Bool {
  return false unless state.kind == .Word and state.text == "yield"
  return true when state.context != 0
  state.history[0] == 7
}
pure original(s: Cursor, minimum: Int) -> Bool {
  minimum == 0 and follows(s)
}
pure specialized(s: Cursor, minimum: Int) -> Bool {
  minimum == 0 and s.kind == .Word and s.text == "yield" and follows(s)
}
proc make(s: Cursor) -> Cursor {
  trace += ["arg"]
  s
}
proc second() -> Int {
  trace += ["second"]
  1
}
pure predicate_with_arg(s: Cursor, n: Int) -> Bool {
  return false unless s.kind == .Word and s.text == "yield"
  n == 1
}
proc failing_arg() -> Result[Int] {
  trace += ["failure"]
  defer { trace += ["defer"] }
  fail "argument-failure"
}

let off = Cursor(kind: .Other, text: "yield", context: 0, history: [])
let different = Cursor(kind: .Word, text: "yieldish", context: 0, history: [])
let on = Cursor(kind: .Word, text: "yield", context: 1, history: [])
let history = Cursor(kind: .Word, text: "yield", context: 0, history: [7])
let bad = Cursor(kind: .Word, text: "yield", context: 0, history: [])
let mode = args[0]
if mode == "total" {
  assert !original(off, 0) and !specialized(off, 0)
  assert !original(different, 0) and !specialized(different, 0)
  assert original(on, 0) and specialized(on, 0)
  assert original(history, 0) and specialized(history, 0)
  assert !original(bad, 1) and !specialized(bad, 1)
  var mutable_copy = history
  let retained = mutable_copy
  mutable_copy.history[0] = 8
  assert original(retained, 0) and specialized(retained, 0)
  assert !original(mutable_copy, 0) and !specialized(mutable_copy, 0)
  assert retained.history == [7] and mutable_copy.history == [8]
  print "7 paired values; retained 7; updated 8"
} else if mode == "bad-original" {
  print original(bad, 0)
} else if mode == "bad-specialized" {
  print specialized(bad, 0)
} else if mode == "arg-original-off" {
  print predicate_with_arg(make(off), second())
  print trace.join(",")
} else if mode == "arg-naive-off" {
  print (make(off).kind == .Word and make(off).text == "yield" and predicate_with_arg(make(off), second()))
  print trace.join(",")
} else if mode == "arg-original-on" {
  print predicate_with_arg(make(on), second())
  print trace.join(",")
} else if mode == "arg-naive-on" {
  print (make(on).kind == .Word and make(on).text == "yield" and predicate_with_arg(make(on), second()))
  print trace.join(",")
} else if mode == "checked-original" {
  let result = try { predicate_with_arg(make(off), failing_arg()?) }
  assert result is Err(_)
  print trace.join(",")
  print "error"
} else if mode == "checked-naive" {
  let result = try { make(off).kind == .Word and make(off).text == "yield" and predicate_with_arg(make(off), failing_arg()?) }
  assert result == Ok(false)
  print trace.join(",")
  print "success"
} else if mode == "fatal-original" {
  let zero = args[1].parse_int() ?? 0
  print predicate_with_arg(off, 1 / zero)
} else if mode == "fatal-naive" {
  let zero = args[1].parse_int() ?? 0
  print (off.kind == .Word and off.text == "yield" and predicate_with_arg(off, 1 / zero))
} else { assert false }
