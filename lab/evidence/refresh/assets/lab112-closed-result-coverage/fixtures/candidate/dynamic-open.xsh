use alpha as a
pure classify(r: Any) -> Str {
  match r {
    Ok(_) => "ok"
    Err(a.Fault.Shared {code}) => f"{code}"
    Err(a.Fault.Missing {..}) => "missing"
  }
}
