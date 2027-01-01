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

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  emit("policy", 10)?
  let shape = [4, 32, 128]
  let x = bf16_const(shape, dev, 11)?
  let eps = 1.0e-5
  # Large-magnitude probe (real hidden states are O(1)-O(100) after residuals)
  let xbig32 = tensor.scale(tensor.astype(x, "f32")?, 50.0)?
  let xbig = tensor.astype(xbig32, "bf16")?
  let curbig = glimmer.rms_core(xbig, eps, dev)?
  let fastbig = tensor.rms_norm(xbig, eps)?
  tensor.eval(curbig)?
  tensor.eval(fastbig)?
  let cb32 = tensor.astype(curbig, "f32")?
  let fb32 = tensor.astype(fastbig, "f32")?
  tensor.eval(cb32)?
  tensor.eval(fb32)?
  emit("qk_big_vs_fast_big", diffs(tensor.read_f32(cb32)?, tensor.read_f32(fb32)?)?)?
  # f32 fast vs manual on the big tensor
  let xb32sq = tensor.mul(xbig32, xbig32)?
  let bsum = tensor.sum(xb32sq, -1)?
  let bmean = tensor.scale(bsum, -1.0)?
  let bmean2 = tensor.scale(tensor.sum(tensor.mul(xbig32, xbig32)?, -1)?, 1.0 / 128.0)?
  let eps_tb = tensor.from_f32([1], [eps], dev)?
  let eps_bb = tensor.broadcast_to(eps_tb, [4, 32])?
  let binv = tensor.rsqrt(tensor.add(bmean2, eps_bb)?)?
  let binv_r = tensor.reshape(binv, [4, 32, 1])?
  let binv_b = tensor.broadcast_to(binv_r, shape)?
  let bmanual = tensor.mul(xbig32, binv_b)?
  let bfast = tensor.rms_norm(xbig32, eps)?
  tensor.eval(bmanual)?
  tensor.eval(bfast)?
  emit("rms_f32_big_manual_vs_fast", diffs(tensor.read_f32(bmanual)?, tensor.read_f32(bfast)?)?)?
  # current path: f32 manual then cast bf16
  let cur = glimmer.rms_core(x, eps, dev)?
  let fast_bf16 = tensor.rms_norm(x, eps)?
  tensor.eval(cur)?
  tensor.eval(fast_bf16)?
  let cur32 = tensor.astype(cur, "f32")?
  let fast32 = tensor.astype(fast_bf16, "f32")?
  tensor.eval(cur32)?
  tensor.eval(fast32)?
  emit("qk_bf16_vs_fast_bf16", diffs(tensor.read_f32(cur32)?, tensor.read_f32(fast32)?)?)?
  # centered norm: manual rms f32 vs fast rms f32, then same rest
  let x32 = tensor.astype(x, "f32")?
  tensor.eval(x32)?
  let ones = tensor.from_f32([128], [1.0 for i in range(128)], dev)?
  let w = bf16_const([128], dev, 7)?
  let manual = glimmer.centered_norm(x, w, eps, ones, dev)?
  # fast centered: astype f32, rms_norm f32, scale (1+w) f32, mul, cast bf16
  let r = tensor.rms_norm(x32, eps)?
  let w32 = tensor.astype(w, "f32")?
  let scale = tensor.add(w32, ones)?
  let s_shape = tensor.shape(x32)?
  let w_r = tensor.reshape(scale, [1, 1, 128])?
  let w_b = tensor.broadcast_to(w_r, s_shape)?
  let out32 = tensor.mul(r, w_b)?
  let fast_centered = tensor.astype(out32, "bf16")?
  tensor.eval(manual)?
  tensor.eval(fast_centered)?
  let m32 = tensor.astype(manual, "f32")?
  let fc32 = tensor.astype(fast_centered, "f32")?
  tensor.eval(m32)?
  tensor.eval(fc32)?
  emit("centered_manual_vs_fast", diffs(tensor.read_f32(m32)?, tensor.read_f32(fc32)?)?)?
  # f32 rms: manual rms_core_f32 vs tensor.rms_norm(x32)
  let x32_sq = tensor.mul(x32, x32)?
  let summed = tensor.sum(x32_sq, -1)?
  let mean = tensor.scale(summed, 1.0 / 128.0)?
  let eps_t = tensor.from_f32([1], [eps], dev)?
  let eps_b = tensor.broadcast_to(eps_t, [4, 32])?
  let var_eps = tensor.add(mean, eps_b)?
  let inv = tensor.rsqrt(var_eps)?
  let inv_r = tensor.reshape(inv, [4, 32, 1])?
  let inv_b = tensor.broadcast_to(inv_r, shape)?
  let manual_r = tensor.mul(x32, inv_b)?
  tensor.eval(manual_r)?
  tensor.eval(r)?
  emit("rms_f32_manual_vs_fast", diffs(tensor.read_f32(manual_r)?, tensor.read_f32(r)?)?)?
  Ok(())
}
