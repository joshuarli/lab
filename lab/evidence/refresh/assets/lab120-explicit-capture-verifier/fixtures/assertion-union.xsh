error First = A
error Second = B
pure first(flag: Bool) -> Result[Int, First] {
  if flag { Err(First.A()) } else { Ok(1) }
}
pure second(flag: Bool) -> Result[Int, Second] {
  if flag { Err(Second.B()) } else { Ok(2) }
}
pure captured(flag: Bool) -> Result[Int, Union[First, Second]] {
  try {
    assert flag
    let _ = first(flag)?
    second(!flag)?
  }
}
