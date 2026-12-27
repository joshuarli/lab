error First = A
error Second = B
error Third = C
pure first(flag: Bool) -> Result[Int, First] {
  if flag { Err(First.A()) } else { Ok(1) }
}
pure second(flag: Bool) -> Result[Int, Second] {
  if flag { Err(Second.B()) } else { Ok(2) }
}
pure third(flag: Bool) -> Result[Int, Third] { if flag { Err(Third.C()) } else { Ok(3) } }
pure captured(flag: Bool) -> Result[Int, Union[First, Second]] {
  try {
    let _ = first(flag)?
    let _ = second(!flag)?
    third(flag)?
  }
}
