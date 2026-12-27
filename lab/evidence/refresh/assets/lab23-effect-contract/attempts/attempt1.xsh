type Leaf = {value: Int, label: Str}
type Root = {leaf: Leaf, alternate: Leaf, other: Int}
type Deep = {root: Root}
type Indexed = {items: List[Leaf]}
type ULeaf = {value: UInt}
type URoot = {leaf: ULeaf, other: Int}
type SLeaf = {text: Str}
type SRoot = {leaf: SLeaf, other: Int}
type StatsLike = {blanks: Int, blobs: Map[Str, Int], code: Int, comments: Int}
type StatsRoot = {leaf: StatsLike, other: Int}
type NarrowStats = {code: Int}
type NarrowRoot = {leaf: NarrowStats, other: Int}

# Pure exact Phase A witness. Runtime arguments and result not scalar.
pure nested_add(state: Root, delta: Int, divisor: Int) -> Root {
  var out = state
  out.leaf.value += delta / divisor
  out
}
# Same local nested store in the original loop/poll context.
pure nested_loop(state: Root, count: Int) -> Root {
  var out = state
  var i = 0
  while i < count {
    out.leaf.value += 1
    i += 1
  }
  out
}
# Valid language, deliberately refused by narrow admission.
pure deeper_add(state: Deep, delta: Int) -> Deep {
  var out = state
  out.root.leaf.value += delta
  out
}
pure indexed_add(state: Indexed, index: Int, delta: Int) -> Indexed {
  var out = state
  out.items[index].value += delta
  out
}
pure nested_sub(state: Root, delta: Int) -> Root {
  var out = state
  out.leaf.value -= delta
  out
}
pure nested_uint(state: URoot, delta: Int) -> URoot {
  var out = state
  out.leaf.value += delta
  out
}
pure nested_str(state: SRoot, delta: Str) -> SRoot {
  var out = state
  out.leaf.text += delta
  out
}
pure nested_stats(state: StatsRoot, delta: Int) -> StatsRoot {
  var out = state
  out.leaf.code += delta
  out
}
pure nested_narrow_stats(state: NarrowRoot, delta: Int) -> NarrowRoot {
  var out = state
  out.leaf.code += delta
  out
}

# Effectful and reentrant target writes, intentionally outside native admission.
proc rhs_mutates(mutating: Root, delta: Int) [io] -> Root {
  var out = mutating
  let alias = out
  defer { print "state=${out.leaf.value};other=${out.other};old=${alias.leaf.value};old-other=${alias.other}" }
  out.leaf.value += if true {
    out.leaf.value = delta
    out.other = 99
    print "rhs"
    1
  } else { 0 }
  out
}
proc indexed_rhs_fault(state: Indexed, a: Int, b: Int) [io] {
  var out = state
  defer { print "cleanup=${out.items[0].value}" }
  out.items[if true { print "selector"; 99 } else { 0 }].value += if true {
    print "rhs"
    a / b
  } else { 0 }
}

let mode = args[0]
let a = args[1].parse_int() ?? -1
let b = args[2].parse_int() ?? -1
let divisor = args[3].parse_int() ?? 0
# Interpreter construction, with retained old root and inner leaf.
let leaf = Leaf(value: a, label: "inner")
let state = Root(leaf:, alternate: leaf, other: 42)
if mode == "success" {
  let old = state
  let retained = state.leaf
  for delta in [-b, 0, b] {
    let updated = nested_add(state, delta, divisor)
    assert updated.leaf.value == a + delta / divisor
    assert updated.leaf.label == "inner"
    assert updated.alternate == retained
    assert updated.other == 42
    assert state == old and retained == leaf
  }
  let accumulated = nested_loop(state, 3)
  assert accumulated.leaf.value == a + 3
  assert accumulated.alternate == leaf and state == old and retained == leaf
  let deep = deeper_add(Deep(root: state), b)
  assert deep.root.leaf.value == a + b and deep.root.alternate == leaf
  let indexed = indexed_add(Indexed(items: [leaf]), 0, b)
  assert indexed.items[0].value == a + b and leaf.value == a
  let subtracted = nested_sub(state, b)
  assert subtracted.leaf.value == a - b
  let unsigned_result = nested_uint(URoot(leaf: ULeaf(value: 5), other: 42), 2)
  assert unsigned_result.leaf.value == 7
  let appended = nested_str(SRoot(leaf: SLeaf(text: "a"), other: 42), "é")
  assert appended.leaf.text == "aé"
  # Dynamic actual construction; empty/nonempty Map branches.
  for nonempty in [false, true] {
    let blobs: Map[Str, Int] = if nonempty { {"kept": b} } else { {} }
    let compact = StatsLike(blanks: a, blobs:, code: b, comments: divisor)
    let stats = StatsRoot(leaf: compact, other: 43)
    let updated = nested_stats(stats, a)
    assert updated.leaf.code == a + b
    assert updated.leaf.blanks == a and updated.leaf.blobs == blobs and updated.leaf.comments == divisor
    assert updated.other == 43 and stats.leaf.code == b and compact.code == b
    # Narrow structural view can still carry this real compact representation.
    let narrow: NarrowRoot = stats
    let result = nested_narrow_stats(narrow, a)
    assert result.leaf.code == a + b and narrow.leaf.code == b
  }
  print "positive, loop, aliases, five refusal shapes, Stats and width-subtyped Stats: ok"
} else if mode == "fault" {
  defer { print "retained=${state.leaf.value};shared=${state.alternate.value};other=${state.other}" }
  let result = nested_add(state, b, divisor)
  print "unexpected completion=${result.leaf.value}"
} else if mode == "uint-fault" {
  let original = URoot(leaf: ULeaf(value: 1), other: 42)
  defer { print "retained=${original.leaf.value};other=${original.other}" }
  let result = nested_uint(original, b)
  print "unexpected completion=${result.leaf.value}"
} else if mode == "rhs" {
  let result = rhs_mutates(state, b)
  assert result.leaf.value == b + 1 and result.other == 99
  assert result.alternate == leaf and state.leaf.value == a and state.other == 42
  print "post-rhs current leaf observed"
} else if mode == "rhs-fault" {
  let result = rhs_mutates(state, b)
  print "unexpected completion=${result.leaf.value}"
} else if mode == "selector-fault" {
  indexed_rhs_fault(Indexed(items: [leaf]), b, divisor)
} else if mode == "deadline" {
  let result = within 100ms {
    defer { print "cleanup=${state.leaf.value};other=${state.other}" }
    let completed = nested_loop(state, 1000000000)
    print "completed=${completed.leaf.value}"
    completed.leaf.value
  }
  match result {
    Ok(_) => assert false
    Err(failure) => assert failure is Timeout
  }
  assert state.leaf == leaf and state.alternate == leaf and state.other == 42
  print "caught Timeout; snapshot intact"
} else { assert false }
