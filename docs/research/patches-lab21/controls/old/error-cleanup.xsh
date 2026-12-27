proc failed() [io, error] -> Result[Bool, Error] {
  print "condition fails"
  fail "fixture failure"
}
proc guarded() [io, error] -> Result[Unit, Error] {
  defer { print "ordinary defer" }
  errdefer { eprint "error defer" }
  print "never payload" when failed()?
  Ok(())
}
match guarded() {
  Ok(_) => print "unexpected ok"
  Err(failure) => print $failure.message
}
