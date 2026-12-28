use alpha
use beta
pure classify(problem: Error) -> Str {
  match problem {
    alpha.SameName.OutOfRange {..} => "alpha-range"
    beta.SameName.OutOfRange {..} => "beta-range"
    alpha.SameName.Misaligned {..} => "alpha-align"
    beta.SameName.Misaligned {..} => "beta-align"
    else => "other"
  }
}
pure report(result: Result[Int, Error]) -> Str {
  match result {
    Ok(value) => f"ok:{value}"
    Err(problem) => f"{classify(problem)}/{alpha.classify(problem)}/{beta.classify(problem)}/{problem.message}"
  }
}
pure retained(n: Int) -> Result[Int, Error] {
  let saved = alpha.make(n)
  match saved { Ok(_) => beta.make(0), Err(problem) => Err(problem) }
}
print (report(alpha.make(1)))
print (report(alpha.make(0)))
print (report(beta.make(0)))
print (report(alpha.make(-1)))
print (report(beta.make(-1)))
print (report(retained(0)))
print (report(retained(1)))
