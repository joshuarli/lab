error TarError = Invalid
pure octal_field(block: Bytes, start: Int, length: Int) -> Result[Int] {
  let end = start + length
  var position = start
  while position < end and (block.byte_at(position) ?? 0) == 32 { position += 1 }
  var value = 0
  while position < end {
    let digit = block.byte_at(position) ?? 0
    break when digit == 0 or digit == 32
    if digit < 48 or digit > 55 { return Err(TarError.Invalid("corrupted octal value in tar header")) }
    value = value * 8 + digit - 48
    position += 1
  }
  Ok(value)
}
