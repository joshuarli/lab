use alpha as a
pure classify(r: Result[Int, a.Fault]) -> Str {
  match r {
    Ok(_) => "ok"
    Err(a.Fault.Shared {code, code}) => f"{code}"
    Err(a.Fault.Missing {..}) => "missing"
  }
}
