##! Reduced weight-free quantized_matmul probe at the Glimmer 1.5 30B oQ4e decode shapes.
##! usage: xsh decode_qmm.xsh gpu

let dev = if args.len() > 0 { args.get(0)? } else { "gpu" }

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc bf16_const(shape: List[Int], device: Str) -> Result[Tensor, Error] {
  var n = 1
  for d in shape {
    n = n * d
  }
  let raw = tensor.from_f32(shape, [0.01 + (i % 13).float() * 0.001 for i in range(n)], device)?
  tensor.astype(raw, "bf16")
}

proc u32_const(shape: List[Int], device: Str) -> Result[Tensor, Error] {
  let cols = shape.get(1)?
  let one = tensor.from_u32([1, cols], [i + 1 for i in range(cols)], device)?
  tensor.broadcast_to(one, shape)
}

proc probe(name: Str, x: Tensor, rows: Int, cols: Int, dev: Str) -> Result[Unit, Error] {
  let w = u32_const([rows, cols / 8], dev)?
  let s = bf16_const([rows, cols / 64], dev)?
  let b = bf16_const([rows, cols / 64], dev)?
  tensor.eval(w)?
  tensor.eval(s)?
  tensor.eval(b)?
  # warm
  let warm = tensor.quantized_matmul(x, w, s, b, true, 4, 64, "affine")?
  tensor.eval(warm)?
  # 8 ops summed, one eval
  var best = 0
  var count = 0
  for trial in range(4) {
    let t0 = time.now()
    var acc = tensor.quantized_matmul(x, w, s, b, true, 4, 64, "affine")?
    for i in range(7) {
      acc = tensor.add(acc, tensor.quantized_matmul(x, w, s, b, true, 4, 64, "affine")?)?
    }
    tensor.eval(acc)?
    let t1 = time.now()
    let ms = t1 - t0
    if trial > 0 {
      best += ms
      count += 1
    }
  }
  let us = best.float() * 1000.0 / (8.0 * count.float())
  let bytes = rows.float() * (cols.float() / 2.0 + 4.0 * cols.float() / 64.0)
  emit(name + ".us_per_op", us)?
  emit(name + ".gb_per_s", bytes / (us * 1000.0))?
  emit(name + ".mb", bytes / 1000000.0)?
  Ok(())
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let hidden = 6656
  let x = bf16_const([1, hidden], dev)?
  tensor.eval(x)?
  probe("q_4096x6656", x, 4096, hidden, dev)?
  probe("kv_256x6656", x, 256, hidden, dev)?
  probe("up_19968x6656", x, 19968, hidden, dev)?
  probe("head_202048x6656", x, 202048, hidden, dev)?
  let up = bf16_const([1, 19968], dev)?
  tensor.eval(up)?
  probe("down_6656x19968", up, hidden, 19968, dev)?
  Ok(())
}
