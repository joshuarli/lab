pure mixed(flag: Bool, seed: Int, values: List[Int]) -> Int {
  var choose = flag
  var opposite = !flag
  var data = values
  let saved = data
  var count = seed
  if choose {
    opposite = false
    data[0] = count
  } else {
    choose = true
    opposite = true
  }
  if opposite {
    count += 1
  }
  if choose {
    return data[0] + saved[0] + count
  }
  0
}
pure main() -> Int { mixed(true, 7, [1, 2]) }
print main()
