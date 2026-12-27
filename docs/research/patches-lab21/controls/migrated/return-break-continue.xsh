pure choose(n: Int) -> Int {
  if n == 1 { return 1 }
  if n == 2 { return 2 }
  if n == 4 {} else {
    return 3
  }

  4
}

pure loop_value(n: Int) -> Int {
  var result = 0
  for i in range(n) {
    if i == 0 { continue }
    if i > 2 { break }
    if i == 5 {} else {
      result += i
    }
  }

  result
}

print choose(1)
print choose(2)
print choose(3)
print choose(4)
print loop_value(5)
