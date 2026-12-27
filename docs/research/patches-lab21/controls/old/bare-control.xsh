proc early() [io] {
  return when true
  print "unreachable"
}
pure loop_value() -> Int {
  let value = loop {
    break 3 if true
  }
  value
}
pure bare_loop() -> Int {
  var n = 0
  loop {
    n += 1
    break when n == 2
  }
  n
}
early()
print (loop_value())
print (bare_loop())
