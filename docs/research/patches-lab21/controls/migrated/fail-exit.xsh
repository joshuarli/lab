proc refused(c: Bool) [error] -> Result[Int, Error] {
  if c { return Err(error.failure("refused")) }
  7
}

match refused(true) {
  Err(problem) => print $problem.message
  Ok(_) => print "unexpected ok"
}

if false {} else {
  exit 4
}
