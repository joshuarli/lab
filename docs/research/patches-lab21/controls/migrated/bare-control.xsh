proc early() [io] {
  if true { return }
  print "unreachable"
}

pure loop_value() -> Int {
  let value = loop {
  if true { break 3 }
}
  value
}

pure bare_loop() -> Int {
  var n = 0
  loop {
    n += 1
    if n == 2 { break }
  }

  n
}

early()
print loop_value()
print bare_loop()
