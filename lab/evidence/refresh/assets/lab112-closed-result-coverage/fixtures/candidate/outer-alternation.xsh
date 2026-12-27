use alpha as a
pure classify(r: Result[Int, a.Fault]) -> Str {
  match r {
    Ok(_) => "ok"
    Err(a.Fault.Shared {..}) | Err(a.Fault.Missing {..}) => "failure"
  }
}
