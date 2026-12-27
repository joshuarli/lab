pure flip(flag: Bool) -> Bool { !flag }
pure from_param(flag: Bool) -> Bool { flip(flag) }
pure default_flip(flag: Bool = true) -> Bool { !flag }
pure optional_flip(flag: Bool?) -> Bool { !(flag ?? false) }
pure both(first: Bool, second: Bool) -> Bool { first and second }
pure fail_bool(zero: Int) -> Bool { 1 / zero > 0 }
proc tracked(label: Str, flag: Bool) -> Bool {
  print $label
  flag
}

let mode = args[0]
if mode == "computed" {
  let n = args[1].parse_int() ?? 0
  assert n > 0 and n % 2 == 0
  var count = 0
  for i in range(0, n) {
    let result = flip(i % 2 == 0)
    if result { count += 1 }
  }
  print $count
} else if mode == "bound" {
  let n = args[1].parse_int() ?? 0
  assert n > 0 and n % 2 == 0
  var count = 0
  for i in range(0, n) {
    let flag: Bool = i % 2 == 0
    let result = flip(flag)
    if result { count += 1 }
  }
  print $count
} else if mode == "routes" {
  assert !flip(true)
  assert flip(false)
  assert !from_param(true)
  assert from_param(false)
  assert !default_flip()
  assert default_flip(false)
  assert !optional_flip(true)
  assert optional_flip(null)
  print "literal; parameter; default; optional"
} else if mode == "effects-original" {
  assert !both(tracked("first", false), tracked("second", true))
  print "false"
} else if mode == "effects-bound" {
  let first = tracked("first", false)
  let second = tracked("second", true)
  assert !both(first, second)
  print "false"
} else if mode == "effects-naive" {
  let second = tracked("second", true)
  let first = tracked("first", false)
  assert !both(first, second)
  print "false"
} else if mode == "fatal-original" {
  let zero = args[1].parse_int() ?? 0
  print both(false, fail_bool(zero))
} else if mode == "fatal-bound" {
  let zero = args[1].parse_int() ?? 0
  let first = false
  let second = fail_bool(zero)
  print both(first, second)
} else if mode == "fatal-naive" {
  let zero = args[1].parse_int() ?? 0
  print (false and fail_bool(zero))
} else { assert false }
