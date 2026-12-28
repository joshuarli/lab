proc leaf(n: Int) [io] -> Int {
  print "entered"
  10 / n
}
proc caller(n: Int) [io] -> Int {
  leaf(n) + 1
}
print ${caller(2)}
