proc announce(label: Str) [io] { print $label }
pure numbers(n: Int) -> List[Int] {
  collect {
    yield 1 when n > 0
    yield @[2, 3] unless n == 0
  }
}
announce("keep") when true
announce("drop") unless true
print (numbers(1).len())
print "print keep" when true
eprint "eprint keep" unless false
