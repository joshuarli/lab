var total = 1
let snapshot = total
proc increment() -> Int {
  total += 1
  total
}
print (increment()) $total $snapshot
