proc failed() [error, io] -> Result[Bool, Error] {
  print "condition fails"
  return Err(error.failure("fixture failure"))
}

proc guarded() [error, io] -> Result[Unit, Error] {
  defer { print "ordinary defer" }
  errdefer { eprint "error defer" }
  if failed()? { print "never payload" }
  Ok(())
}

match guarded() {
  Ok(_) => print "unexpected ok"
  Err(failure) => print $failure.message
}
