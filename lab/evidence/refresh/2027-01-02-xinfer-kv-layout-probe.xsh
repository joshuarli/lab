# Weight-free synthetic probe of one full-attention layer's decode step at long context (bf16,
# kv_heads 2, head_dim 128, n=1):
# old: position-major cache [L, kv, dim] -> concat axis 0 -> transpose [1,0,2] -> reshape
# new: head-first cache [kv, L, dim] -> concat axis 1 -> reshape
proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc zeros(shape: List[Int], device: Str) -> Result[Tensor, Error] {
  var n = 1
  for d in shape { n = n * d }
  let raw = tensor.from_f32(shape, [0.01 for i in range(n)], device)?
  tensor.astype(raw, "bf16")
}

proc old_step(kv: Tensor, vv: Tensor, q4: Tensor, dev: Str, L: Int) -> Result[Tensor, Error] {
  let kt = tensor.reshape(tensor.transpose(kv, [1, 0, 2])?, [1, 2, L, 128])?
  let vt = tensor.reshape(tensor.transpose(vv, [1, 0, 2])?, [1, 2, L, 128])?
  let c = tensor.sdpa_windowed(q4, kt, vt, 0.0883883, -1)?
  tensor.reshape(tensor.transpose(c, [0, 2, 1, 3])?, [1, 4096])
}

proc new_step(kv: Tensor, vv: Tensor, q4: Tensor, dev: Str, L: Int) -> Result[Tensor, Error] {
  let k4 = tensor.reshape(kv, [1, 2, L, 128])?
  let v4 = tensor.reshape(vv, [1, 2, L, 128])?
  let c = tensor.sdpa_windowed(q4, k4, v4, 0.0883883, -1)?
  tensor.reshape(tensor.transpose(c, [0, 2, 1, 3])?, [1, 4096])
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  let L = argv.get(1)?.parse_int()?
  let q = zeros([1, 32, 1, 128], dev)?
  let kold = zeros([L, 2, 128], dev)?
  let vold = zeros([L, 2, 128], dev)?
  let knew = zeros([2, L, 128], dev)?
  let vnew = zeros([2, L, 128], dev)?
  let qrow = zeros([1, 1, 128], dev)?
  let nk_old = zeros([1, 2, 128], dev)?
  let nk_new = zeros([2, 1, 128], dev)?
  tensor.eval(q)?
  tensor.eval(kold)?
  tensor.eval(vold)?
  tensor.eval(knew)?
  tensor.eval(vnew)?
  var old_ms = 0
  var new_ms = 0
  for trial in range(4) {
    let t0 = time.now()
    let ck = tensor.concatenate([kold, nk_old], 0)?
    let cv = tensor.concatenate([vold, zeros([1, 2, 128], dev)?], 0)?
    let r1 = old_step(ck, cv, q, dev, L + 1)?
    tensor.eval(r1)?
    let t1 = time.now()
    let ck2 = tensor.concatenate([knew, nk_new], 1)?
    let cv2 = tensor.concatenate([vnew, zeros([2, 1, 128], dev)?], 1)?
    let r2 = new_step(ck2, cv2, q, dev, L + 1)?
    tensor.eval(r2)?
    let t2 = time.now()
    if trial > 0 {
      old_ms += (t1 - t0)
      new_ms += (t2 - t1)
    }
  }
  emit("one_full_layer_old_ms", old_ms.float() / 3.0)?
  emit("one_full_layer_new_ms", new_ms.float() / 3.0)?
  Ok(())
}
