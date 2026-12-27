error First = A
error Second = B
pure first(flag: Bool) -> Result[Int, First] {
  if flag { Err(First.A()) } else { Ok(1) }
}
pure second(flag: Bool) -> Result[Int, Second] {
  if flag { Err(Second.B()) } else { Ok(2) }
}
pure opened(flag: Bool) -> Result[Int, Error] { first(flag) }
pure captured(flag: Bool) -> Result[Int, Union[First, Second]] {
  try {
    let _ = first(flag)?
    let _ = opened(flag)?
    second(!flag)?
  }
}
