error DeclaredProblem = Bad(message: Str)
pure report(result: Result[Int, Error]) -> Str {
  match result {
    Ok(value) => f"ok:{value}"
    Err(problem) => problem.message
  }
}
pure classify(problem: Error) -> Str {
  match problem {
    DeclaredProblem.Bad {..} => problem.message
    else => "other"
  }
}
pure parsed(text: Str) -> Result[Int, Error] { text.parse_int() }
pure declared() -> Result[Int, Error] { Err(DeclaredProblem.Bad(message: "declared")) }
print (report(parsed("73")))
print (report(parsed("bad")))
print (report(parsed("")))
print (report(declared()))
print (classify(DeclaredProblem.Bad(message: "declared")))
