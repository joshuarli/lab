use alpha as a
pure classify(r: Result[Int, a.Fault]) -> Str {
  match r {
    Ok(_) => "ok"
    Err(is a.Fault) => "failure"
  }
}
