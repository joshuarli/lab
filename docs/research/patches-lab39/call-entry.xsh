# Source-only allocation controls: actual XTS donor fieldless meaning_rank and yield_follows body.
use src.core.model
use src.scanner.scanner

enum Meaning { Value, Inlined, Type, Unknown, Absent }
const yield_none = 0
pure meaning_rank(found: Meaning, next: Meaning) -> Meaning {
  return next when found == .Absent
  return found when next == .Absent
  return .Unknown when found == .Unknown or next == .Unknown
  return .Value when found == .Value or next == .Value
  if found == .Inlined or next == .Inlined { .Inlined } else { .Type }
}
pure yield_follows(state: scanner.Cursor) -> Bool {
  return false unless state.kind == .Word and state.text == "yield"
  return true when state.context.yield_context != yield_none
  let after = scanner.peek(state)
  !after.newline and after.kind in [scanner.Word, scanner.Quoted, scanner.Integer, scanner.Numeric, scanner.TemplateHead, scanner.NoSubstitutionTemplate]
}
# Deliberately restricted projection-only proxy: measured inputs all false.
pure projected_guard(kind: scanner.Kind, text: Str) -> Bool {
  return false unless kind == .Word and text == "yield"
  true
}
pure first(text: Str) -> scanner.Cursor {
  scanner.first(model.Source(id: model.FileId(0), name: "test.ts", text: text))
}

let mode = args[0]
let n = args[1].parse_int() ?? 0
assert n > 0
let tags: List[Meaning] = [.Absent, .Type, .Inlined, .Value, .Unknown]
let off_a = first("yieldish")
let off_b = first("name")
var checksum = 0
if mode == "verify" {
  for i in range(0, 5) {
    for j in range(0, 5) {
      let a = tags[i]
      let b = tags[j]
      let expected = tags[if i > j { i } else { j }]
      let inline: Meaning = if a == .Absent { b } else if b == .Absent { a } else if a == .Unknown or b == .Unknown { .Unknown } else if a == .Value or b == .Value { .Value } else if a == .Inlined or b == .Inlined { .Inlined } else { .Type }
      assert meaning_rank(a, b) == expected and inline == expected
    }
  }
  assert !yield_follows(off_a) and !yield_follows(off_b)
  assert !projected_guard(off_a.kind, off_a.text) and !projected_guard(off_b.kind, off_b.text)
  assert !yield_follows(first("+")) and !yield_follows(first("'yield'"))
  assert yield_follows(first("yield x"))
  var changed = first("yield\nx")
  let retained = changed
  assert !yield_follows(retained)
  changed.context.yield_context = 1
  assert yield_follows(changed) and !yield_follows(retained)
  print "25 enum transitions; false/true/retained cursor controls"
} else if mode == "enum-call" {
  for i in range(0, n) {
    let a = tags[i % 5]
    let b = tags[(i / 5) % 5]
    let value = meaning_rank(a, b)
    if value == .Unknown { checksum += 1 }
  }
  print $checksum
} else if mode == "enum-inline" {
  for i in range(0, n) {
    let a = tags[i % 5]
    let b = tags[(i / 5) % 5]
    let value: Meaning = if a == .Absent { b } else if b == .Absent { a } else if a == .Unknown or b == .Unknown { .Unknown } else if a == .Value or b == .Value { .Value } else if a == .Inlined or b == .Inlined { .Inlined } else { .Type }
    if value == .Unknown { checksum += 1 }
  }
  print $checksum
} else if mode == "cursor-call" {
  for i in range(0, n) {
    let s = if i % 2 == 0 { off_a } else { off_b }
    let value = yield_follows(s)
    if value { checksum += 1 }
  }
  print $checksum
} else if mode == "cursor-inline" {
  for i in range(0, n) {
    let s = if i % 2 == 0 { off_a } else { off_b }
    let value = if !(s.kind == .Word and s.text == "yield") { false } else if s.context.yield_context != yield_none { true } else {
      let after = scanner.peek(s)
      !after.newline and after.kind in [scanner.Word, scanner.Quoted, scanner.Integer, scanner.Numeric, scanner.TemplateHead, scanner.NoSubstitutionTemplate]
    }
    if value { checksum += 1 }
  }
  print $checksum
} else if mode == "projected-call" {
  for i in range(0, n) {
    let s = if i % 2 == 0 { off_a } else { off_b }
    let kind = s.kind
    let text = s.text
    let value = projected_guard(kind, text)
    if value { checksum += 1 }
  }
  print $checksum
} else if mode == "projected-inline" {
  for i in range(0, n) {
    let s = if i % 2 == 0 { off_a } else { off_b }
    let kind = s.kind
    let text = s.text
    let value = kind == .Word and text == "yield"
    if value { checksum += 1 }
  }
  print $checksum
} else { assert false }
