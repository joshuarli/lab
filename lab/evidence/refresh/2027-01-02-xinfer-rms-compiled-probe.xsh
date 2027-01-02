proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc mk(shape: List[Int], device: Str, seed: Int, scale: Float) -> Result[Tensor, Error] {
  var n = 1
  for d in shape {
    n = n * d
  }
  let raw = tensor.from_f32(shape, [(((i * 37 + seed) % 101).float() * 0.01 - 0.5) * scale for i in range(n)], device)?
  tensor.astype(raw, "bf16")
}

proc diffs(a: List[Float], b: List[Float]) -> Result[Map[Str, Any], Error] {
  var worst = 0.0
  var unequal = 0
  let n = if a.len() < b.len() { a.len() } else { b.len() }
  for i in range(n) {
    let x = a.get(i)?
    let y = b.get(i)?
    let d = (x - y).abs()
    if d > worst { worst = d }
    if x != y { unequal += 1 }
  }
  Ok({max_abs: worst, unequal: unequal, n: n})
}

proc manual_norm(x: Tensor, eps: Float, device: Str, dtype: Str) -> Result[Tensor, Error] {
  let shape = tensor.shape(x)?
  let rank = shape.len()
  let last = shape.get(rank - 1)?
  let x32 = if dtype == "f32" { x } else { tensor.astype(x, "f32")? }
  let sq = tensor.mul(x32, x32)?
  let summed = tensor.sum(sq, -1)?
  let mean = tensor.scale(summed, 1.0 / last.float())?
  var prefix: List[Int] = []
  for j in range(rank - 1) {
    prefix += [shape.get(j)?]
  }
  let eps_t = tensor.from_f32([1], [eps], device)?
  let eps_b = tensor.broadcast_to(eps_t, prefix)?
  let inv = tensor.rsqrt(tensor.add(mean, eps_b)?)?
  var inv_shape: List[Int] = []
  for j in range(rank - 1) {
    inv_shape += [shape.get(j)?]
  }
  inv_shape += [1]
  let inv_b = tensor.broadcast_to(tensor.reshape(inv, inv_shape)?, shape)?
  let out32 = tensor.mul(x32, inv_b)?
  if dtype == "f32" {
    Ok(out32)
  } else {
    tensor.astype(out32, dtype)
  }
}

proc readf(t: Tensor) -> Result[List[Float], Error] {
  let f = if tensor.dtype(t)? == "f32" { t } else { tensor.astype(t, "f32")? }
  tensor.eval(f)?
  tensor.read_f32(f)
}

proc case(name: Str, shape: List[Int], dtype: Str, scale: Float, device: Str, eps: Float) -> Result[Unit, Error] {
  let x = if dtype == "f32" {
    let b = mk(shape, device, 11, scale)?
    tensor.astype(b, "f32")?
  } else {
    mk(shape, device, 11, scale)?
  }
  let got = tensor.rms_norm(x, eps)?
  let want = manual_norm(x, eps, device, dtype)?
  emit(name, diffs(readf(got)?, readf(want)?)?)?
  Ok(())
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let d = argv.get(0)?
  let eps = 1.0e-5
  case("bf16_q_1", [1, 32, 128], "bf16", 1.0, d, eps)?
  case("bf16_q_big", [1, 32, 128], "bf16", 50.0, d, eps)?
  case("bf16_q_chunk", [64, 32, 128], "bf16", 50.0, d, eps)?
  case("bf16_k_1", [1, 8, 128], "bf16", 1.0, d, eps)?
  case("bf16_k_big", [1, 8, 128], "bf16", 50.0, d, eps)?
  case("bf16_embed", [1, 4096], "bf16", 1.0, d, eps)?
  case("f32_q_chunk", [64, 32, 128], "f32", 50.0, d, eps)?
  Ok(())
}
