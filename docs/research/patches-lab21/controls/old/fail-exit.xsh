proc refused(c: Bool) [error] -> Result[Int, Error] {
  fail "refused" if c
  7
}
match refused(true) {
  Err(problem) => print $problem.message
  Ok(_) => print "unexpected ok"
}
exit 4 unless false
