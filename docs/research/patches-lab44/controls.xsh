use route_left as left
use route_right as right

enum Meaning { Value, Inlined, Type, Unknown, Absent }
type Alias = Meaning
enum Payload { PayloadEmpty, PayloadValue(Int) }
enum Wire: Str { WireOne = "one", WireTwo = "two" }

# Exact actual XTS body, apart from local module placement.
pure meaning_rank(found: Meaning, next: Meaning) -> Meaning {
  return next when found == .Absent
  return found when next == .Absent
  return .Unknown when found == .Unknown or next == .Unknown
  return .Value when found == .Value or next == .Value
  if found == .Inlined or next == .Inlined { .Inlined } else { .Type }
}
pure meaning_nested(found: Meaning, next: Meaning) -> Meaning {
  if found == .Absent { next } else if next == .Absent { found } else if found == .Unknown or next == .Unknown { .Unknown } else if found == .Value or next == .Value { .Value } else if found == .Inlined or next == .Inlined { .Inlined } else { .Type }
}
# Independent numeric rank witness, no public enum coercion.
pure int_rank_early(found: Int, next: Int) -> Int {
  return next when found == 0
  return found when next == 0
  return 4 when found == 4 or next == 4
  return 3 when found == 3 or next == 3
  if found == 2 or next == 2 { 2 } else { 1 }
}
pure int_rank_nested(found: Int, next: Int) -> Int {
  if found == 0 { next } else if next == 0 { found } else if found == 4 or next == 4 { 4 } else if found == 3 or next == 3 { 3 } else if found == 2 or next == 2 { 2 } else { 1 }
}
pure step_int(x: Int) -> Int { x + 1 }
pure step_bool(flag: Bool) -> Bool { !flag }
pure tag_bool(value: Meaning) -> Bool { value == .Unknown }
pure tag_return(value: Int) -> Meaning {
  if value == 0 { .Absent } else { .Unknown }
}
pure int_default(a: Int, b: Int = 2) -> Int { a + b }
pure tag_default(a: Meaning, b: Meaning = .Type) -> Meaning {
  if a == .Absent { b } else { a }
}
pure alias_eq(a: Alias, b: Meaning) -> Bool { a == b }
pure payload_eq(a: Payload, b: Payload) -> Bool { a == b }
pure wire_eq(a: Wire, b: Wire) -> Bool { a == b }
pure nominal_eq(a: left.Choice, b: left.Choice) -> Bool { a == b }
pure dynamic_eq(a: Any, b: Any) -> Bool { a == b }
pure require_meaning(value: Any) -> Result[Meaning] { value.require(Meaning) }
pure fail_tag(zero: Int) -> Meaning {
  let _ = 1 / zero
  return .Type
}
proc tracked(label: Str, value: Meaning) -> Meaning {
  print $label
  value
}

if args[0] == "success" {
  let tags: List[Meaning] = [.Absent, .Type, .Inlined, .Value, .Unknown]
  for i in range(0, 5) {
    for j in range(0, 5) {
      let expected = if i > j { i } else { j }
      let a = tags[i]
      let b = tags[j]
      assert step_int(i) == i + 1
      assert step_bool(i < j) == !(i < j)
      assert int_rank_early(i, j) == expected
      assert int_rank_nested(i, j) == expected
      assert meaning_rank(a, b) == tags[expected]
      assert meaning_nested(a, b) == tags[expected]
      assert tag_bool(a) == (i == 4)
      let expected_tag: Meaning = if i == 0 { .Absent } else { .Unknown }
      assert tag_return(i) == expected_tag
    }
  }
  assert int_default(5) == 7
  assert int_default(5, 3) == 8
  assert tag_default(.Absent) == .Type
  assert tag_default(.Absent, .Value) == .Value
  let alias: Alias = .Absent
  assert alias_eq(alias, .Absent)
  assert !alias_eq(alias, .Type)
  assert payload_eq(PayloadValue(3), PayloadValue(3))
  assert !payload_eq(PayloadValue(3), PayloadValue(4))
  assert wire_eq(.WireOne, .WireOne)
  assert !wire_eq(.WireOne, .WireTwo)
  assert "one".require(Wire)? == .WireOne
  assert nominal_eq(left.Same, left.Same)
  assert !nominal_eq(left.Same, left.Other)
  let a: Any = left.Same
  let b: Any = right.Same
  assert !dynamic_eq(a, b)
  assert dynamic_eq(a, a)
  assert b.require(left.Choice) is Err(_)
  let known: Any = Absent
  assert require_meaning(known) == Ok(Absent)
  assert require_meaning(a) is Err(_)
  assert meaning_rank(tracked("first", .Unknown), tracked("second", .Value)) == .Unknown
  print "25 rank pairs; defaults; aliases; payload; wire; nominal; eager"
} else if args[0] == "fatal" {
  let zero = args[1].parse_int() ?? 0
  print (meaning_rank(.Unknown, fail_tag(zero)) == .Unknown)
} else { assert false }
