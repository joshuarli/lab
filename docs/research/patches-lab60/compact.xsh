type Token = {value: Int, label: Str}

pure choose(row: Token, cold: Bool, depth: Int) -> Int {
  return choose(row, cold, depth - 1) when depth > 0
  if cold {
    var place = row.value
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    place += 1
    return place
  }
  row.value + 1
}

proc scoped(flag: Bool) {
  var kept = Token(value: 0, label: "outer")
  if flag {
    let owned = Token(value: 1, label: "left")
    defer { print f"defer:{owned.label}" }
    kept = owned
  } else {
    let owned = Token(value: 2, label: "right")
    defer { print f"defer:{owned.label}" }
    kept = owned
  }
  let owned = Token(value: 3, label: "after")
  print f"kept:{kept.label}; after:{owned.label}"
}

let mode = args[0]
let row = Token(value: 1, label: "fixture")
if mode == "hot" {
  let n = args[1].parse_int() ?? 0
  let depth = args[2].parse_int() ?? 0
  assert n > 0 and depth >= 0
  var total = 0
  for _ in range(n) { total += choose(row, false, depth) }
  assert total == n * 2
  print $total
} else if mode == "cold" {
  assert choose(row, true, 2) == 65
  print "cold:65"
} else if mode == "scope" {
  scoped(true)
  scoped(false)
} else if mode == "fault" {
  defer { print "cleanup" }
  print "before"
  let _ = choose(Token(value: 9223372036854775807, label: "overflow"), true, 2)
  print "unreachable"
} else { assert false }
