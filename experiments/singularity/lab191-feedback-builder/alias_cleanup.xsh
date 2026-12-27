use src.contracts.failure
proc witness(fail: Bool) [error] -> Result[Bytes, failure.LinkError] {
  var out = match bytes.zero(3) { Ok(value) => value; Err(_) => { return Err(failure.malformed("owned", "reserve")) } }
  let before = out
  defer { print "cleanup ${before.hex()}" }
  let first = bytes.with_le(out, 65, 1, offset: 0)
  if first == null { return Err(failure.malformed("owned", "first write")) }
  out = first
  if before != b"\x00\x00\x00" { return Err(failure.malformed("owned", "first alias")) }
  if fail { return Err(failure.malformed("owned","early failure")) }
  let after = out
  let second = bytes.with_le(out, out.byte_at(0) ?? 0, 1, offset: 1)
  if second == null { return Err(failure.malformed("owned", "second write")) }
  out = second
  if after != b"A\x00\x00" { return Err(failure.malformed("owned", "second alias")) }
  Ok(out)
}
match witness(false) {
  Ok(value) => print "success ${value.hex()}"
  Err(_) => print "unexpected"
}
match witness(true) {
  Ok(_) => print "unexpected"
  Err(failure.LinkError.Malformed {message, ..}) => print "failure ${message}"
  Err(_) => print "unexpected"
}
