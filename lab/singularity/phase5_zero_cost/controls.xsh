use src.contracts.abi
use src.contracts.linker
use src.contracts.object
use src.contracts.request
use src.elf.object as reader

# Exact expression from XLD a18d27b6 src/linker/assemble.xsh::join.
pure local_count(parts: List[linker.Part]) -> Int {
  [symbol for part in parts for symbol in part.symbols if symbol.bind == abi.STB_LOCAL].len()
}
# Exact branches from XTS 296bb334 src/parser/parser.xsh::duplicate_members.
pure conflict_method(prior: List[Int]) -> Bool { ![kind for kind in prior if kind != 2].is_empty() }
pure conflict_getter(prior: List[Int]) -> Bool { ![kind for kind in prior if kind != 4].is_empty() }
pure conflict_setter(prior: List[Int]) -> Bool { ![kind for kind in prior if kind != 3].is_empty() }

# Eager traversal must still evaluate a later failing projection/predicate.
pure late_projection_count(data: List[Int], indices: List[Int]) -> Int {
  [data[index] for index in indices if index >= 0].len()
}
pure late_projection_empty(data: List[Int], indices: List[Int]) -> Bool {
  ![data[index] for index in indices if index >= 0].is_empty()
}
pure late_predicate(data: List[Int], indices: List[Int]) -> Bool {
  ![index for index in indices if data[index] >= 0].is_empty()
}
# Retained list cannot be replaced by scalar sink.
pure retain_list(prior: List[Int]) -> Int {
  let retained = [kind for kind in prior if kind != 2]
  retained.len() + retained[0]
}
pure local_reference(parts: List[linker.Part]) -> Int {
  var count = 0
  for part in parts {
    for symbol in part.symbols {
      if symbol.bind == abi.STB_LOCAL { count += 1 }
    }
  }
  count
}
pure repeat_local(parts: List[linker.Part], rounds: Int) -> Int {
  var count = 0
  for index in range(rounds) { count += local_count(parts) }
  count
}
pure repeat_conflict(prior: List[Int], rounds: Int) -> Int {
  var count = 0
  for index in range(rounds) {
    if conflict_method(prior) { count += 1 }
    if conflict_getter(prior) { count += 1 }
    if conflict_setter(prior) { count += 1 }
  }
  count
}
proc load(path: Str) [fs, error] -> Result[linker.Part] {
  let parsed = reader.parse(path, fp"{path}".read_bytes()?, request.Limits())?
  Ok(linker.Part(sections: parsed.sections, symbols: parsed.symbols, relocations: parsed.relocations))
}
proc main(mode: Str, first: Str, second: Str) [io, fs, error] {
  if mode == "xts" {
    # Prior kinds from actual duplicate/accessor cases in forms.xsh and members.xsh
    # (member_class property=1, method=2, getter=3, setter=4).
    for prior in [[3], [4], [1], [2], [], [3, 4], [2, 2]] {
      print f"{conflict_method(prior)}:{conflict_getter(prior)}:{conflict_setter(prior)}"
    }
    print f"retained:{retain_list([2, 3, 4])}"
    return
  }
  if mode == "fault-count" {
    defer { print "cleanup" }
    print f"{late_projection_count([5], [0, 99])}"
    return
  }
  if mode == "fault-empty" {
    defer { print "cleanup" }
    print f"{late_projection_empty([5], [0, 99])}"
    return
  }
  if mode == "fault-predicate" {
    defer { print "cleanup" }
    print f"{late_predicate([5], [0, 99])}"
    return
  }
  if mode == "measure-xts" or mode == "measure-xts-zero" {
    let rounds = if mode == "measure-xts-zero" { 0 } else { 10000 }
    print f"{repeat_conflict([3, 4], rounds)}"
    return
  }
  let parts = [load(first)?, load(second)?]
  if mode == "xld" {
    print f"{local_count(parts)}:{local_reference(parts)}"
    print f"empty:{local_count([])}"
    return
  }
  let rounds = if mode == "measure-xld-zero" { 0 } else { 1000 }
  print f"{repeat_local(parts, rounds)}"
}
