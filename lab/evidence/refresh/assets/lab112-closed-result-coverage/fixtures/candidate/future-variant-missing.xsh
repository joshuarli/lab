error Expanded = Shared(code: Int) | Missing | NewlyAdded
pure classify(r: Result[Int, Expanded]) -> Str {
  match r {
    Ok(_) => "ok"
    Err(Expanded.Shared {code}) => f"{code}"
    Err(Expanded.Missing) => "missing"
  }
}
