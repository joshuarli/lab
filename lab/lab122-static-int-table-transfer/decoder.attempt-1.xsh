use hash
use bytes

export pure validate(data: Bytes, expected: Str) -> Result[Int, Str] {
  if hash.sha256(data).hex() != expected { return Err("digest") }
  if data.len() < 16 { return Err("size") }
  if bytes.read_le(data, 8, 0) != 3550327668384289624 { return Err("header") }
  guard let count = bytes.read_signed(data, 8, 8, "little") else { return Err("count") }
  let payload = data.len() - 16
  if payload % 8 != 0 { return Err("shape") }
  if count < 16 or count != payload / 8 { return Err("count") }
  Ok(count)
}

pure decode_count(data: Bytes, count: Int) -> Result[List[Int], Str] {
  var values: List[Int] = []
  for index in range(count) {
    guard let value = bytes.read_signed(data, 16 + index * 8, 8, "little") else { return Err("read") }
    values += [value]
  }
  Ok(values)
}

export pure decode(data: Bytes, expected: Str) -> Result[List[Int], Str] {
  guard let count = validate(data, expected) else { |error| return Err(error) }
  decode_count(data, count)
}

export pure route(data: Bytes, expected: Str, reference: List[Int], packed: Bool) -> Result[List[Int], Str] {
  guard let count = validate(data, expected) else { |error| return Err(error) }
  if count != reference.len() { return Err("reference") }
  if packed { return decode_count(data, count) }
  Ok(reference)
}

export pure checked_index(values: List[Int], index: Int) -> Int? {
  if index < 0 or index >= values.len() { return null }
  values[index]
}
