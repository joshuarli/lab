use glimmer

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc bf16_const(shape: List[Int], device: Str, seed: Int) -> Result[Tensor, Error] {
  var n = 1
  for d in shape {
    n = n * d
  }
  let raw = tensor.from_f32(shape, [((i * 37 + seed) % 101).float() * 0.01 - 0.5 for i in range(n)], device)?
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

proc manual_centered(x: Tensor, weight: Tensor, ones: Tensor, eps: Float, device: Str) -> Result[Tensor, Error] {
  let x32 = tensor.astype(x, "f32")?
  let shape = tensor.shape(x32)?
  let rank = shape.len()
  let last = shape.get(rank - 1)?
  let sq = tensor.mul(x32, x32)?
  let summed = tensor.sum(sq, -1)?
  let mean = tensor.scale(summed, 1.0 / last.float())?
  var prefix: List[Int] = []
  for j in range(rank - 1) {
    prefix += [shape.get(j)?]
  }
  let eps_t = tensor.from_f32([1], [eps], device)?
  let eps_b = tensor.broadcast_to(eps_t, prefix)?
  let var_eps = tensor.add(mean, eps_b)?
  let inv = tensor.rsqrt(var_eps)?
  var inv_shape: List[Int] = []
  for j in range(rank - 1) {
    inv_shape += [shape.get(j)?]
  }
  inv_shape += [1]
  let inv_r = tensor.reshape(inv, inv_shape)?
  let base = tensor.mul(x32, tensor.broadcast_to(inv_r, shape)?)?
  let w32 = tensor.astype(weight, "f32")?
  let scale = tensor.add(w32, ones)?
  var w_shape: List[Int] = []
  for j in range(rank - 1) {
    w_shape += [1]
  }
  w_shape += [last]
  let w_r = tensor.reshape(scale, w_shape)?
  let out = tensor.mul(base, tensor.broadcast_to(w_r, shape)?)?
  tensor.astype(out, "bf16")
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  emit("policy", 10)?
  let shape = [4, 32, 128]
  let x = bf16_const(shape, dev, 11)?
  let xbig = tensor.astype(tensor.scale(tensor.astype(x, "f32")?, 50.0)?, "bf16")?
  let w = bf16_const([128], dev, 7)?
  let ones = tensor.from_f32([128], [1.0 for i in range(128)], dev)?
  let eps = 1.0e-5
  let m1 = manual_centered(x, w, ones, eps, dev)?
  let f1 = tensor.centered_rms_norm(x, w, ones, eps)?
  tensor.eval(m1)?
  tensor.eval(f1)?
  let m1_32 = tensor.astype(m1, "f32")?
  let f1_32 = tensor.astype(f1, "f32")?
  tensor.eval(m1_32)?
  tensor.eval(f1_32)?
  emit("centered_small", diffs(tensor.read_f32(m1_32)?, tensor.read_f32(f1_32)?)?)?
  let m2 = manual_centered(xbig, w, ones, eps, dev)?
  let f2 = tensor.centered_rms_norm(xbig, w, ones, eps)?
  tensor.eval(m2)?
  tensor.eval(f2)?
  let m2_32 = tensor.astype(m2, "f32")?
  let f2_32 = tensor.astype(f2, "f32")?
  tensor.eval(m2_32)?
  tensor.eval(f2_32)?
  emit("centered_big", diffs(tensor.read_f32(m2_32)?, tensor.read_f32(f2_32)?)?)?
  # also bf16 raw bits: compare via read as f32 is lossy at bf16 precision; use u32 read of bf16? skip.
  Ok(())
}
