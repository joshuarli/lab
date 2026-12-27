error LocalError = First(message: Str) | Second(message: Str)
pure first(fails: Bool) -> Result[Int, LocalError] {
  if fails { Err(LocalError.First(message: "first")) } else { Ok(1) }
}
proc cleanup(fails: Bool) [] -> Result[Unit, LocalError] {
  return Err(LocalError.Second(message: "cleanup")) when fails
  Ok(())
}
proc capture_cleanup(first_fails: Bool, cleanup_fails: Bool) [error] -> Result[Int, LocalError] {
  try { defer cleanup(cleanup_fails)?; first(first_fails)? }
}
for first_fails in [false, true] {
  for second_fails in [false, true] {
    let result = capture_cleanup(first_fails, second_fails)
    match result {
      Ok(value) => print f"ok:{value}"
      Err(problem) => match problem {
        LocalError.First {message} => print f"first:{message}"
        LocalError.Second {message} => print f"second:{message}"
      }
    }
  }
}
