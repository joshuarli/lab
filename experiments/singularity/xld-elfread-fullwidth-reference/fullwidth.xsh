pure u64(data: Bytes, at: Int) -> Int {
  if at < 0 or at >= data.len() or data.len() - at < 8 { -1 } else { bytes.read_le(data, 8, at) ?? 0 }
}


proc main() {
  let seed = args[0] as Int
  let data_empty = b""
  print f"empty {u64(data_empty, 0)}"
  let data_short = bytes.from_ints([1, 2, 3, 4, 5, 6, 7]) ?? b""
  print f"short {u64(data_short, 0)}"
  let data_zero = bytes.from_ints([0, 0, 0, 0, 0, 0, 0, 0]) ?? b""
  print f"zero {u64(data_zero, 0)}"
  let data_ff = bytes.from_ints([255, 255, 255, 255, 255, 255, 255, 255]) ?? b""
  print f"ff {u64(data_ff, 0)}"
  let data_highbit = bytes.from_ints([0, 0, 0, 0, 0, 0, 0, 128]) ?? b""
  print f"highbit {u64(data_highbit, 0)}"
  let data_max = bytes.from_ints([255, 255, 255, 255, 255, 255, 255, 127]) ?? b""
  print f"max {u64(data_max, 0)}"
  let data_lowbit = bytes.from_ints([1, 0, 0, 0, 0, 0, 0, 0]) ?? b""
  print f"lowbit {u64(data_lowbit, 0)}"
  let data_endian = bytes.from_ints([1, 2, 3, 4, 5, 6, 7, 8]) ?? b""
  print f"endian {u64(data_endian, 0)}"
  let data_endian_reversed = bytes.from_ints([8, 7, 6, 5, 4, 3, 2, 1]) ?? b""
  print f"endian-reversed {u64(data_endian_reversed, 0)}"
  let data_negative = bytes.from_ints([1, 2, 3, 4, 5, 6, 7, 8]) ?? b""
  print f"negative {u64(data_negative, -1)}"
  let data_min = bytes.from_ints([1, 2, 3, 4, 5, 6, 7, 8]) ?? b""
  print f"min {u64(data_min, (-9223372036854775807 - 1))}"
  let data_max_offset = bytes.from_ints([1, 2, 3, 4, 5, 6, 7, 8]) ?? b""
  print f"max-offset {u64(data_max_offset, 9223372036854775807)}"
  let data_len = bytes.from_ints([1, 2, 3, 4, 5, 6, 7, 8]) ?? b""
  print f"len {u64(data_len, 8)}"
  let data_beyond = bytes.from_ints([1, 2, 3, 4, 5, 6, 7, 8]) ?? b""
  print f"beyond {u64(data_beyond, 9)}"
  let data_one_short = bytes.from_ints([1, 2, 3, 4, 5, 6, 7, 8]) ?? b""
  print f"one-short {u64(data_one_short, 1)}"
  let data_unaligned = bytes.from_ints([17, 1, 2, 3, 4, 5, 6, 7, 8, 19]) ?? b""
  print f"unaligned {u64(data_unaligned, 1)}"
  let data_last_valid = bytes.from_ints([17, 19, 1, 2, 3, 4, 5, 6, 7, 8]) ?? b""
  print f"last-valid {u64(data_last_valid, 2)}"
  let data_last_too_late = bytes.from_ints([17, 19, 1, 2, 3, 4, 5, 6, 7, 8]) ?? b""
  print f"last-too-late {u64(data_last_too_late, 3)}"
  let data_sentinel_valid = bytes.from_ints([11, 255, 255, 255, 255, 255, 255, 255, 255, 22]) ?? b""
  print f"sentinel-valid {u64(data_sentinel_valid, 1)}"
  let data_sentinel_invalid = bytes.from_ints([11, 255, 255, 255, 255, 255, 255, 255, 255, 22]) ?? b""
  print f"sentinel-invalid {u64(data_sentinel_invalid, 3)}"
  let varying = bytes.from_ints([(i * 37 + seed * 11) % 256 for i in range(23)]) ?? b""
  for at in range(-1, 25) { print f"vary-{at} {u64(varying, at)}" }
}
main()
