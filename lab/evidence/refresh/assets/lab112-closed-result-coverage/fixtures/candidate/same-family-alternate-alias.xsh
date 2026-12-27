use alpha as a
use alpha as other
pure classify(r: Result[Int, a.Fault]) -> Str {
  let label = match r {
    Ok(_) => "ok"
    Err(other.Fault.Shared {code}) => f"{code}"
    Err(a.Fault.Missing {..}) => "missing"
  }
  label
}
