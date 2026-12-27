use alpha as a
use beta as alpha
pure classify(r: Result[Int, a.Fault]) -> Str {
  match r {
    Ok(_) => "ok"
    Err(a.Fault.Shared {code}) => f"{code}"
    Err(a.Fault.Missing {..}) => "missing"
  }
}
