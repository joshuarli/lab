proc mark() -> Int {
  print "side effect"
  7
}
let x = mark()
print "after"
