##! Ordinary module Beta with its own nominal error family.
## Same terminal family and variant names as Alpha, different declaration.
export error SameName = OutOfRange(message: Str) | Misaligned(message: Str)
## Construct one ordinary result.
export pure make(n: Int) -> Result[Int, Error] {
  if n > 0 { Ok(n) } else if n == 0 { Err(SameName.OutOfRange(message: "beta-range")) } else { Err(SameName.Misaligned(message: "beta-align")) }
}
## Only match Beta's own variants.
export pure classify(problem: Error) -> Str {
  match problem {
    SameName.OutOfRange {..} => "beta-range"
    SameName.Misaligned {..} => "beta-align"
    else => "other"
  }
}
