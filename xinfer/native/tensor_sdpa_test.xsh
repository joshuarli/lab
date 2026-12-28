type ValidCase = {name: Str, tq: Int, tkv: Int, heads: Int, kv_heads: Int, dim: Int, window: Int,
                  scale: Float, q: List[Float], k: List[Float], v: List[Float]}
type InvalidCase = {name: Str, tq: Int, tkv: Int, heads: Int, kv_heads: Int, dim: Int, window: Int, scale: Float}
type CaseFile = {valid: List[ValidCase], invalid: List[InvalidCase]}

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc additive_mask(tq: Int, tkv: Int, window: Int) -> List[Float] {
  var values: List[Float] = []
  for i in range(tq) {
    let aligned = tkv - tq + i
    for j in range(tkv) {
      if j <= aligned and (window < 0 or aligned - j < window) {
        values += [0.0]
      } else {
        values += [-1.0e30]
      }
    }
  }
  values
}

proc ones(count: Int) -> List[Float] {
  [0.25 + (i % 5).float() * 0.125 for i in range(count)]
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0) ?? "cpu"
  let root = fs.open_root(p".")?
  let cases = json.decode(root.read_text(p"cases.json")?)?.require(CaseFile)?
  for c in cases.valid {
    let q = tensor.from_f32([1, c.heads, c.tq, c.dim], c.q, dev)?
    let k = tensor.from_f32([1, c.kv_heads, c.tkv, c.dim], c.k, dev)?
    let v = tensor.from_f32([1, c.kv_heads, c.tkv, c.dim], c.v, dev)?
    let mask = tensor.from_f32([c.tq, c.tkv], additive_mask(c.tq, c.tkv, c.window), dev)?
    let additive = tensor.sdpa(q, k, v, c.scale, mask)?
    let windowed = tensor.sdpa_windowed(q, k, v, c.scale, c.window)?
    tensor.eval(additive)?
    tensor.eval(windowed)?
    emit("valid." + c.name, {additive: tensor.read_f32(additive)?, windowed: tensor.read_f32(windowed)?})?
    tensor.close(q)?
    tensor.close(k)?
    tensor.close(v)?
    tensor.close(mask)?
    tensor.close(additive)?
    tensor.close(windowed)?
  }
  for c in cases.invalid {
    let q = tensor.from_f32([1, c.heads, c.tq, c.dim], ones(c.heads * c.tq * c.dim), dev)?
    let k = tensor.from_f32([1, c.kv_heads, c.tkv, c.dim], ones(c.kv_heads * c.tkv * c.dim), dev)?
    let v = tensor.from_f32([1, c.kv_heads, c.tkv, c.dim], ones(c.kv_heads * c.tkv * c.dim), dev)?
    let code = match tensor.sdpa_windowed(q, k, v, c.scale, c.window) {
      Err(e) => e.message
      Ok(out) => {
        tensor.close(out)?
        "ok"
      }
    }
    emit("invalid." + c.name, code)?
    tensor.close(q)?
    tensor.close(k)?
    tensor.close(v)?
  }
  let q3 = tensor.from_f32([2, 2, 4], ones(16), dev)?
  let k3 = tensor.from_f32([2, 4, 4], ones(32), dev)?
  let v3 = tensor.from_f32([2, 4, 4], ones(32), dev)?
  emit("invalid.rank3", match tensor.sdpa_windowed(q3, k3, v3, 0.5, 2) {
    Err(e) => e.message
    Ok(out) => {
      tensor.close(out)?
      "ok"
    }
  })?
  let qd = tensor.from_f32([1, 2, 2, 4], ones(16), dev)?
  let kb = tensor.astype(tensor.from_f32([1, 1, 4, 4], ones(16), dev)?, "bf16")?
  let vb = tensor.astype(tensor.from_f32([1, 1, 4, 4], ones(16), dev)?, "bf16")?
  emit("invalid.dtype_mismatch", match tensor.sdpa_windowed(qd, kb, vb, 0.5, 2) {
    Err(e) => e.message
    Ok(out) => {
      tensor.close(out)?
      "ok"
    }
  })?
  let kf = tensor.from_f32([1, 1, 4, 4], ones(16), dev)?
  let vf = tensor.from_f32([1, 1, 4, 4], ones(16), dev)?
  let m1 = tensor.from_f32([4], [0.0, 0.0, 0.0, 0.0], dev)?
  emit("invalid.sdpa_mask_rank", match tensor.sdpa(qd, kf, vf, 0.5, m1) {
    Err(e) => e.message
    Ok(out) => {
      tensor.close(out)?
      "ok"
    }
  })?
  let m2 = tensor.from_f32([3, 4], [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dev)?
  emit("invalid.sdpa_mask_shape", match tensor.sdpa(qd, kf, vf, 0.5, m2) {
    Err(e) => e.message
    Ok(out) => {
      tensor.close(out)?
      "ok"
    }
  })?
  Ok(())
}
