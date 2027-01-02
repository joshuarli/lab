# Weight-free synthetic probe: decode-step KV update strategy for the 13 full-attention layers
# (kv_heads 2, head_dim 128, bf16). Compare, per step, over `layers` layers:
#   A concat: cache [kv, L, dim] -> concatenate([cache, new], 1) (copies the whole cache)
#   B slice_update with the old handle kept alive (XSH keeps capability handles to scope exit)
#   C slice_update with the old handle closed right after (refcount 1, like the donor's in-place
#     cache update)
proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc zeros(shape: List[Int], device: Str) -> Result[Tensor, Error] {
  var n = 1
  for d in shape { n = n * d }
  let raw = tensor.from_f32(shape, [0.01 for i in range(n)], device)?
  tensor.astype(raw, "bf16")
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  let L = argv.get(1)?.parse_int()?
  let layers = 13
  let cap = L + 8
  let nk = zeros([2, 1, 128], dev)?
  let nv = zeros([2, 1, 128], dev)?
  tensor.eval(nk)?
  tensor.eval(nv)?
  # A: concat
  var kc = zeros([2, L, 128], dev)?
  var vc = zeros([2, L, 128], dev)?
  tensor.eval(kc)?
  tensor.eval(vc)?
  var a_ms = 0
  for step in range(6) {
    let t0 = time.now()
    for li in range(layers) {
      kc = tensor.concatenate([kc, nk], 1)?
      vc = tensor.concatenate([vc, nv], 1)?
    }
    tensor.eval(kc)?
    tensor.eval(vc)?
    a_ms += (time.now() - t0)
  }
  # B: slice_update, old kept alive (list keeps the old handles)
  var kb = zeros([2, cap, 128], dev)?
  var vb = zeros([2, cap, 128], dev)?
  tensor.eval(kb)?
  tensor.eval(vb)?
  var old_keep: List[Tensor] = []
  var b_ms = 0
  for step in range(6) {
    let t0 = time.now()
    for li in range(layers) {
      old_keep += [kb]
      old_keep += [vb]
      kb = tensor.slice_update(kb, nk, 1, L + step)?
      vb = tensor.slice_update(vb, nv, 1, L + step)?
    }
    tensor.eval(kb)?
    tensor.eval(vb)?
    b_ms += (time.now() - t0)
  }
  # C: slice_update, old closed right after
  var ku = zeros([2, cap, 128], dev)?
  var vu = zeros([2, cap, 128], dev)?
  tensor.eval(ku)?
  tensor.eval(vu)?
  var c_ms = 0
  for step in range(6) {
    let t0 = time.now()
    for li in range(layers) {
      let prev_k = ku
      let prev_v = vu
      ku = tensor.slice_update(prev_k, nk, 1, L + step)?
      vu = tensor.slice_update(prev_v, nv, 1, L + step)?
      tensor.close(prev_k)?
      tensor.close(prev_v)?
    }
    tensor.eval(ku)?
    tensor.eval(vu)?
    c_ms += (time.now() - t0)
  }
  emit("A_concat_ms", a_ms.float() / 4.0)?
  emit("B_slice_update_old_alive_ms", b_ms.float() / 4.0)?
  emit("C_slice_update_old_closed_ms", c_ms.float() / 4.0)?
  Ok(())
}
