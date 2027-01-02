proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let d = argv.get(0)?
  let t = tensor.from_f32([2, 3], [1.5, -2.25, 3.0, 4.125, 5.0, -0.5], d)?
  tensor.eval(t)?
  let raw = tensor.to_le_bytes(t)?
  emit("f32_bytes", raw.len())?
  let expect = bytes.concat([
    bytes.pack_float(1.5, "binary32", "little")?, bytes.pack_float(-2.25, "binary32", "little")?,
    bytes.pack_float(3.0, "binary32", "little")?, bytes.pack_float(4.125, "binary32", "little")?,
    bytes.pack_float(5.0, "binary32", "little")?, bytes.pack_float(-0.5, "binary32", "little")?,
  ])?
  emit("f32_equal", raw == expect)?
  # bf16 round trip matches astype f32 values
  let tb = tensor.astype(t, "bf16")?
  tensor.eval(tb)?
  let bb = tensor.to_le_bytes(tb)?
  emit("bf16_bytes", bb.len())?
  let tf = tensor.astype(tb, "f32")?
  tensor.eval(tf)?
  let rawf = tensor.to_le_bytes(tf)?
  # convert bf16 raw to f32 via from_le_bytes then compare values
  let round = tensor.from_le_bytes([6], "bf16", bb, d)?
  let round32 = tensor.astype(round, "f32")?
  tensor.eval(round32)?
  emit("bf16_roundtrip", tensor.read_f32(round32)? == tensor.read_f32(tf)?)?
  # strided: transpose of [3,2] -> [2,3]
  let t2 = tensor.from_f32([3, 2], [1.5, 4.125, -2.25, 5.0, 3.0, -0.5], d)?
  let tr = tensor.transpose(t2, [1, 0])?
  tensor.eval(tr)?
  let trraw = tensor.to_le_bytes(tr)?
  emit("transpose_equal", trraw == expect)?
  Ok(())
}
