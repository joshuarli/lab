error HeldProblem = Held(message: Str)
proc leaf() [io] -> Result[Int, HeldProblem] {
  print "entered"
  return Err(HeldProblem.Held(message: "held"))
}
proc caller() [io] -> Result[Int, HeldProblem] {
  leaf()
}
match caller() {
  Ok(value) => print $value
  Err(problem) => print ${problem.message}
}
