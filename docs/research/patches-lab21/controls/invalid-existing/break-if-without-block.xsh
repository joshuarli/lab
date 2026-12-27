pure choose(n: Int) -> Int {
  return 1 when n == 1
  return 2 if n == 2
  return 3 unless n == 4
  4
}
pure loop_value(n: Int) -> Int {
  var result = 0
  for i in range(n) {
    continue when i == 0
    break if i > 2
    result += i unless i == 5
  }
  result
}
print (choose(1))
print (choose(2))
print (choose(3))
print (choose(4))
print (loop_value(5))
