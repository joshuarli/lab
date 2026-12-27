proc announce(label: Str) [io] { print $label }

pure numbers(n: Int) -> List[Int] {
  collect {
    if n > 0 { yield 1 }
    if n == 0 {} else {
      yield @[2, 3]
    }
  }
}

if true { announce("keep") }

if true {} else {
  announce("drop")
}

print numbers(1).len()

if true { print "print keep" }

if false {} else {
  eprint "eprint keep"
}
