var total = 1
proc rhs() -> Int {
  total = 8
  2
}
total += rhs()
print $total
total = 1
total = total + rhs()
print $total
