pure nested(n: Int) -> List[Int] {
  var trace: List[Int] = []
  var outer = 0
  loop {
    outer += 1
    var inner = 0
    loop {
      inner += 1
      continue when inner == 2
      trace += [outer * 10 + inner]
      break when inner == 3
    }
    continue when outer == 1
    trace += [outer * 100]
    break when outer >= n
  }
  trace
}
pure guards(text: Str) -> List[Int] {
  var index = 0
  var seen: List[Int] = []
  loop {
    guard let byte = text.byte_at(index) else { break }
    index += 1
    continue when byte == 32
    seen += [byte]
  }
  seen
}
pure early(n: Int) -> Int {
  loop {
    break when n > 0
    return 7
  }
  9
}
assert nested(2) == [11, 13, 21, 23, 200]
assert nested(3) == [11, 13, 21, 23, 200, 31, 33, 300]
assert guards("a b") == [97, 98]
assert guards("") == []
assert early(0) == 7
assert early(1) == 9
print ("six loop checks passed")
