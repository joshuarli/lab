# Boundary sweep leaf: one compiled pure leaf (`locate`) called from an
# interpreted loop. `main` holds the loop and the print, so the translator
# refuses it and every `locate` call crosses the interpreter-to-native
# boundary once. Usage: xsh leaf.xsh COUNT (or native-program COUNT); prints
# the checksum of COUNT binary searches over a 256-entry list.

pure locate(starts: List[Int], size: Int, value: Int) -> Int {
  if value < 0 or value >= size { return -1 }
  var low = 0
  var high = starts.len()
  while high - low > 1 {
    let middle = (low + high) / 2
    if starts[middle] <= value { low = middle } else { high = middle }
  }
  low
}

proc main() {
  let count = if args.len() > 0 { args[0] as Int } else { 1000 }
  var starts: List[Int] = []
  var i = 0
  while i < 256 {
    starts += [i * 16]
    i += 1
  }
  var total = 0
  var n = 0
  while n < count {
    total += locate(starts, 4096, (n * 37) % 4096)
    n += 1
  }
  print f"{total}"
}

main()
