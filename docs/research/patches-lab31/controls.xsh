# Independently authored, no external processes; resource tests create ./scratch in a fresh private cwd.
type Pair = {z: Int, a: Int}
var trace: List[Str] = []
var paths: List[Path] = []
var saved = {outer: {z: 10, a: 20}}
var count = 0

pure literals_original(z: Int, a: Int) -> Pair {
  Pair(z: z, a: a)
}
pure literals_sorted(z: Int, a: Int) -> Pair {
  Pair(a: a, z: z)
}
pure overwritten_total(old: Int, new: Int) -> Pair {
  let base = Pair(z: new, a: 9)
  {z: old, ...base}
}
pure overwritten_total_elided(old: Int, new: Int) -> Pair {
  Pair(z: new, a: 9)
}
pure fatal_original(zero: Int, maximum: Int, one: Int) -> Pair {
  Pair(z: 1 / zero, a: maximum + one)
}
pure fatal_sorted(zero: Int, maximum: Int, one: Int) -> Pair {
  Pair(a: maximum + one, z: 1 / zero)
}
pure fatal_staged(zero: Int, maximum: Int, one: Int) -> Pair {
  let z = 1 / zero
  let a = maximum + one
  Pair(a: a, z: z)
}

proc mark(label: Str, value: Int) -> Int {
  trace += [label]
  value
}
proc step() -> Int {
  count += 1
  trace += ["write"]
  count
}
proc observe() -> Int {
  trace += ["read"]
  count
}
proc checked(label: Str, succeeds: Bool) -> Result[Int] {
  trace += [label + ":body"]
  defer { trace += [label + ":defer"] }
  if !succeeds { fail label }
  7
}
proc owned(label: Str) -> Result[Int] {
  let root = fs.tempdir_in(p"./scratch")?
  let path = root.host_path()?
  paths += [path]
  root.write(p"marker", label)
  trace += [label + ":body"]
  defer {
    let value = root.read_text(p"marker")?
    assert value == label
    trace += [label + ":defer"]
  }
  4
}
proc slow() -> Result[Int] {
  trace += ["slow:start"]
  defer { trace += ["slow:defer"] }
  time.sleep(3s)
  trace += ["slow:end"]
  4
}

proc checked_original(z_ok: Bool, a_ok: Bool) -> Result[Pair] {
  defer { trace += ["outer:defer"] }
  Ok(Pair(z: checked("z", z_ok)?, a: checked("a", a_ok)?))
}
proc checked_sorted(z_ok: Bool, a_ok: Bool) -> Result[Pair] {
  defer { trace += ["outer:defer"] }
  Ok(Pair(a: checked("a", a_ok)?, z: checked("z", z_ok)?))
}
proc checked_staged(z_ok: Bool, a_ok: Bool) -> Result[Pair] {
  defer { trace += ["outer:defer"] }
  let z = checked("z", z_ok)?
  let a = checked("a", a_ok)?
  Ok(Pair(a: a, z: z))
}

proc report(value: Result[Pair]) {
  match value {
    Ok(row) => print f"{row.z},{row.a}"
    Err(e) => print $e.message
  }
  print trace.join(",")
}

let mode = args[0]
if mode == "total" {
  for z in [0, -1, 17] {
    for a in [0, -1, 17] {
      assert literals_original(z, a) == literals_sorted(z, a)
      assert overwritten_total(z, a) == overwritten_total_elided(z, a)
    }
  }
  print "18 equalities"
} else if mode == "fatal-original" {
  defer { print "outer-defer" }
  let zero = args[1].parse_int() ?? 0
  let maximum = args[2].parse_int() ?? 0
  print fatal_original(zero, maximum, 1).z
} else if mode == "fatal-sorted" {
  defer { print "outer-defer" }
  let zero = args[1].parse_int() ?? 0
  let maximum = args[2].parse_int() ?? 0
  print fatal_sorted(zero, maximum, 1).z
} else if mode == "fatal-staged" {
  defer { print "outer-defer" }
  let zero = args[1].parse_int() ?? 0
  let maximum = args[2].parse_int() ?? 0
  print fatal_staged(zero, maximum, 1).z
} else if mode == "effect-original" {
  let row = Pair(z: mark("z", 5), a: mark("a", 9))
  print f"{row.z},{row.a}"
  print trace.join(",")
} else if mode == "effect-sorted" {
  let row = Pair(a: mark("a", 9), z: mark("z", 5))
  print f"{row.z},{row.a}"
  print trace.join(",")
} else if mode == "effect-staged" {
  let z = mark("z", 5)
  let a = mark("a", 9)
  let row = Pair(a: a, z: z)
  print f"{row.z},{row.a}"
  print trace.join(",")
} else if mode == "mutation-original" {
  let row = Pair(z: step(), a: observe())
  print f"{row.z},{row.a}"
  print trace.join(",")
} else if mode == "mutation-sorted" {
  let row = Pair(a: observe(), z: step())
  print f"{row.z},{row.a}"
  print trace.join(",")
} else if mode == "mutation-staged" {
  let z = step()
  let a = observe()
  let row = Pair(a: a, z: z)
  print f"{row.z},{row.a}"
  print trace.join(",")
} else if mode == "checked-original" {
  report(checked_original(args[1] == "yes", args[2] == "yes"))
} else if mode == "checked-sorted" {
  report(checked_sorted(args[1] == "yes", args[2] == "yes"))
} else if mode == "checked-staged" {
  report(checked_staged(args[1] == "yes", args[2] == "yes"))
} else if mode == "overwrite-original" {
  let base = Pair(z: 99, a: 2)
  let row = {z: mark("dead", 5), ...base}
  print f"{row.z},{row.a}"
  print trace.join(",")
} else if mode == "overwrite-elided" {
  let row = Pair(z: 99, a: 2)
  print f"{row.z},{row.a}"
  print trace.join(",")
} else if mode == "overwrite-staged" {
  let base = Pair(z: 99, a: 2)
  let _ = mark("dead", 5)
  print f"{base.z},{base.a}"
  print trace.join(",")
} else if mode == "overwrite-fatal-original" {
  let base = Pair(z: 99, a: 2)
  let zero = args[1].parse_int() ?? 0
  let row = {z: 1 / zero, ...base}
  print $row.z
} else if mode == "overwrite-fatal-elided" {
  print 99
} else if mode == "overwrite-fatal-staged" {
  let base = Pair(z: 99, a: 2)
  let zero = args[1].parse_int() ?? 0
  let _ = 1 / zero
  print $base.z
} else if mode == "update-original" {
  let result = try {
    saved = {...saved, outer.z: mark("z", 1), outer.a: checked("a", false)?}
  }
  assert result is Err(_)
  print f"{saved.outer.z},{saved.outer.a}"
  print trace.join(",")
} else if mode == "update-staged" {
  let result = try {
    let z = mark("z", 1)
    let a = checked("a", false)?
    saved = {...saved, outer.a: a, outer.z: z}
  }
  assert result is Err(_)
  print f"{saved.outer.z},{saved.outer.a}"
  print trace.join(",")
} else if mode == "update-partial-invalid" {
  let result = try {
    saved.outer.z = mark("z", 1)
    saved.outer.a = checked("a", false)?
  }
  assert result is Err(_)
  print f"{saved.outer.z},{saved.outer.a}"
  print trace.join(",")
} else if mode == "resource-original" or mode == "resource-sorted" or mode == "resource-staged" {
  assert !p"./scratch".exists()?
  p"./scratch".mkdir()
  let row = if mode == "resource-original" {
    Pair(z: owned("z")?, a: owned("a")?)
  } else if mode == "resource-sorted" {
    Pair(a: owned("a")?, z: owned("z")?)
  } else {
    let z = owned("z")?
    let a = owned("a")?
    Pair(a: a, z: z)
  }
  print f"{row.z},{row.a}"
  print trace.join(",")
  assert paths.len() == 2
  for p in paths { assert !p.exists()? }
  print "both released"
} else if mode == "deadline-original" or mode == "deadline-sorted" or mode == "deadline-staged" {
  let caught = within 100ms {
    if mode == "deadline-original" {
      Pair(z: slow()?, a: mark("a", 9))
    } else if mode == "deadline-sorted" {
      Pair(a: mark("a", 9), z: slow()?)
    } else {
      let z = slow()?
      let a = mark("a", 9)
      Pair(a: a, z: z)
    }
  }
  assert caught is Err(is Timeout)
  print trace.join(",")
  print "timeout"
} else { assert false }
