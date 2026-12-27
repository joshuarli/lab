const bytes_aggregate = [b"\xff\x00"]
pure bytes_aggregate_refused() -> Int { bytes_aggregate[0].len() }
pure bytes_slice_refused(data: Bytes) -> Bytes { data.slice(1, length: 2) }
pure bytes_read_le_refused(data: Bytes) -> Int { bytes.read_le(data, 2, 0) ?? -1 }
pure bytes_call_operand_refused(data: Bytes) -> Bytes { data }
pure bytes_nested_operand_refused(data: Bytes) -> Int { bytes_call_operand_refused(data).len() }
pure bytes_append_refused(data: Bytes) -> Bytes {
  var output = data
  output = bytes.concat([output, b"x"])
  output
}
proc main() [io, error] {
  let input = b"A\xff\x00Z"
  let little = b"\xff\x00"
  let slice = bytes_slice_refused(input)
  let appended = bytes_append_refused(input)
  print f"{bytes_aggregate_refused()}"
  print f"{slice.len()}"
  print f"{bytes_read_le_refused(little)}"
  print f"{bytes_nested_operand_refused(input)}"
  print f"{appended.len()}:{input.len()}"
}
