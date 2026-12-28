##! Ordinary module Alpha with its own nominal error family.
## Same terminal family and variant names as Beta, different declaration.
export error SameName = OutOfRange(message: Str) | Misaligned(message: Str)
## Construct one ordinary result.
export pure make(n: Int) -> Result[Int, Error] {
  if n > 0 { Ok(n) } else if n == 0 { Err(SameName.OutOfRange(message: "alpha-range")) } else { Err(SameName.Misaligned(message: "alpha-align")) }
}
## Only match Alpha's own variants.
export pure classify(problem: Error) -> Str {
  match problem {
    SameName.OutOfRange {..} => "alpha-range"
    SameName.Misaligned {..} => "alpha-align"
    else => "other"
  }
}
