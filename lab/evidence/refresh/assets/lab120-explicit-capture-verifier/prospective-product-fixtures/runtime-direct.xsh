error First = Failed(message: Str)
error Second = Failed(message: Str)
pure first(fails: Bool) -> Result[Int, First] {
  if fails { Err(First.Failed(message: "first")) } else { Ok(1) }
}
pure second(fails: Bool) -> Result[Int, Second] {
  if fails { Err(Second.Failed(message: "second")) } else { Ok(2) }
}
pure captured(first_fails: Bool, second_fails: Bool) -> Result[Int, Union[First, Second]] {
  try { let _ = first(first_fails)?; second(second_fails)? }
}
pure local_capture(first_fails: Bool, second_fails: Bool) -> Result[Int, Union[First, Second]] {
  let local: Result[Int, Union[First, Second]] = try {
    let _ = first(first_fails)?
    second(second_fails)?
  }
  local
}
proc cleanup(fails: Bool) [] -> Result[Unit, Second] {
  return Err(Second.Failed(message: "cleanup")) when fails
  Ok(())
}
proc capture_cleanup(first_fails: Bool, cleanup_fails: Bool) [error] -> Result[Int, Union[First, Second]] {
  try { defer cleanup(cleanup_fails)?; first(first_fails)? }
}
pure label(result: Result[Int, Union[First, Second]]) -> Str {
  match result {
    Ok(value) => f"ok:{value}"
    Err(problem) => match problem {
      left is First => match left {
        First.Failed {message} => f"first:{message}"
      }
      right is Second => match right {
        Second.Failed {message} => f"second:{message}"
      }
    }
  }
}
for first_fails in [false, true] {
  for second_fails in [false, true] {
    let value = label(captured(first_fails, second_fails))
    assert label(local_capture(first_fails, second_fails)) == value
    print $value
    print label(capture_cleanup(first_fails, second_fails))
  }
}
